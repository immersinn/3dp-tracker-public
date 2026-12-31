"""LangGraph ReAct agent for natural-language lineage queries."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.prebuilt import create_react_agent

from .db import get_connection, get_node, list_nodes, search_nodes
from .graph import LineageGraph
from .models import NODE_META_SCHEMAS, EdgeType, NodeType
from .semantic_explanations import (
    RelationshipEndpointError,
    SemanticExplanationError,
    SupportLimitUnavailableError,
    UnknownSemanticTermError,
)
from .semantic_explanations import (
    describe_concept as describe_semantic_concept,
)
from .semantic_explanations import (
    explain_relationship_path as explain_semantic_relationship_path,
)
from .semantic_explanations import (
    explain_support_limit as explain_semantic_support_limit,
)
from .semantic_queries import (
    EntityNotFoundError,
    EntityResolutionStatus,
    EntityTypeError,
    SemanticQueryError,
    StructuralAmbiguityError,
)
from .semantic_queries import (
    find_successful_prints_by_material as find_semantic_successful_prints,
)
from .semantic_queries import (
    get_board_execution_details as get_semantic_board_execution_details,
)
from .semantic_queries import (
    get_project_execution_status as get_semantic_project_execution_status,
)
from .semantic_queries import (
    resolve_entity as resolve_semantic_entity,
)
from .semantic_queries import (
    trace_print_provenance as trace_semantic_print_provenance,
)

_log = logging.getLogger(__name__)


def build_schema_context() -> str:
    lines = ["NODE TYPES AND FIELDS:"]
    for node_type, schema_cls in NODE_META_SCHEMAS.items():
        fields = ", ".join(schema_cls.model_fields.keys())
        lines.append(f"  {node_type.value}: {fields}")

    lines.append("")
    lines.append("EDGE TYPES:")
    for et in EdgeType:
        lines.append(f"  {et.value}")

    lines.append("")
    lines.append("EDGES (from_node --[EDGE_TYPE]--> to_node):")
    lines.append("  Project          --[INCLUDES]-->      PrinterProject")
    lines.append(
        "  Project          --[REFERENCES]-->    SourceLink"
        "        (props.role: inspiration/base/remix)"
    )
    lines.append("  Project          --[DOCUMENTED_BY]--> DocFile")
    lines.append("  CADFile          --[DERIVED_FROM]-->  SourceLink")
    lines.append("  CADFile          --[SLICED_TO]-->     SlicedFile")
    lines.append("  SlicedFile       --[PART_OF]-->       PrinterProject")
    lines.append("  PrinterProject   --[SPAWNED]-->       GCodeFile")
    lines.append("  SlicedFile       --[EXPORTED_TO]-->   GCodeFile")
    lines.append("  GCodeFile        --[PRINTED_AS]-->    Print")
    lines.append(
        "  Print            --[USED_SPOOL]-->    FilamentSpool"
        "     (props.sequence for multi-spool prints)"
    )
    lines.append("  BuildPart        --[REALIZED_BY]-->   Project")
    lines.append("  BuildPart        --[REQUIRES_BOARD]--> PlannedBoard")
    lines.append("  PlannedBoard     --[TARGETS]-->       GCodeFile")
    lines.append("  Print            --[SATISFIES_PLAN]--> PlannedBoard")
    lines.append("  Any node         --[DOCUMENTED_BY]--> DocFile")

    lines.append("")
    lines.append("EXECUTION SEMANTICS:")
    lines.append("  Project.meta.status is the Project lifecycle state.")
    lines.append(
        "  PlannedBoard fulfillment is derived as unstarted, attempted, or satisfied."
    )
    lines.append("  Print.meta.result is the result of one concrete print attempt.")
    lines.append(
        "  Physical artifacts and consumed material require concrete Print evidence;"
        " actual filament comes only from Print --[USED_SPOOL]--> FilamentSpool."
    )

    return "\n".join(lines)


def build_llm(provider: str, model: str) -> BaseChatModel:
    if provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=model)
    elif provider == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(model=model)
    raise ValueError(f"Unknown AGENT_PROVIDER: {provider!r}")


def _to_lc_messages(history: list, current: str) -> list:
    msgs = []
    for m in history:
        role = m.role if hasattr(m, "role") else m.get("role", "")
        content = m.content if hasattr(m, "content") else m.get("content", "")
        if role == "user":
            msgs.append(HumanMessage(content=content))
        elif role == "assistant":
            msgs.append(AIMessage(content=content))
    msgs.append(HumanMessage(content=current))
    return msgs


def _json_model(model) -> dict:
    """Serialize a Pydantic result in the JSON-safe shape tool callers receive."""
    return model.model_dump(mode="json")


def _tool_error(error: ValueError) -> dict:
    """Translate expected semantic errors into stable, LLM-readable tool output."""
    if isinstance(error, UnknownSemanticTermError):
        code = "unknown_semantic_term"
    elif isinstance(error, RelationshipEndpointError):
        code = "invalid_relationship_endpoint"
    elif isinstance(error, SupportLimitUnavailableError):
        code = "support_limit_unavailable"
    elif isinstance(error, EntityNotFoundError):
        code = "not_found"
    elif isinstance(error, EntityTypeError):
        code = "wrong_type"
    elif isinstance(error, StructuralAmbiguityError):
        code = "structural_ambiguity"
    elif isinstance(error, (SemanticExplanationError, SemanticQueryError)):
        code = "invalid_semantic_request"
    else:
        code = "invalid_request"
    return {
        "status": "error",
        "error": {"code": code, "message": str(error)},
        "sources": [],
        "evidence": [],
    }


def _resolve_instance_reference(
    conn, reference: str, expected_type: NodeType
) -> dict | str:
    """Resolve an exact or unique conservative label reference before using an ID."""
    resolution = resolve_semantic_entity(conn, reference, expected_type)
    if resolution.status is EntityResolutionStatus.resolved:
        assert resolution.node is not None
        return resolution.node.id
    if resolution.status is EntityResolutionStatus.disambiguation:
        data = _json_model(resolution)
        return {
            "status": "disambiguation",
            "message": (
                f"Multiple {expected_type.value} nodes match {reference!r}. "
                "Choose one candidate before continuing."
            ),
            **data,
        }

    generic_tokens = {"project", "the"}
    reference_tokens = {
        token
        for token in "".join(
            char.casefold() if char.isalnum() else " " for char in reference
        ).split()
        if token not in generic_tokens
    }
    if reference_tokens and any(len(token) >= 3 for token in reference_tokens):
        candidates = []
        for node in list_nodes(conn, expected_type):
            label_tokens = set(
                "".join(
                    char.casefold() if char.isalnum() else " " for char in node.label
                ).split()
            )
            if reference_tokens <= label_tokens:
                candidates.append(node)
        if len(candidates) == 1:
            return candidates[0].id
        if len(candidates) > 1:
            return {
                "status": "disambiguation",
                "message": (
                    f"Multiple {expected_type.value} nodes match {reference!r}. "
                    "Choose one candidate before continuing."
                ),
                "candidates": [
                    {
                        "id": candidate.id,
                        "type": candidate.type.value,
                        "label": candidate.label,
                    }
                    for candidate in candidates
                ],
            }
    return reference


def _resolve_project_scoped_board_label(conn, label: str, project_id: str) -> dict:
    """Resolve an exact PlannedBoard label within one owning Project."""
    normalized = label.strip()
    if not normalized:
        return {"status": "no_match"}

    rows = conn.execute(
        """
        SELECT DISTINCT board.id
        FROM nodes AS board
        JOIN edges AS requires_board
          ON requires_board.to_id = board.id
         AND requires_board.edge_type = ?
        JOIN nodes AS part
          ON part.id = requires_board.from_id
        JOIN edges AS project_link
          ON project_link.from_id = part.id
         AND project_link.edge_type = ?
         AND project_link.to_id = ?
        WHERE board.type = ?
          AND board.label = ? COLLATE NOCASE
        ORDER BY lower(board.label), board.id
        """,
        (
            EdgeType.requires_board.value,
            EdgeType.realized_by.value,
            project_id,
            NodeType.planned_board.value,
            normalized,
        ),
    ).fetchall()
    candidates = [get_node(conn, row["id"]) for row in rows]
    if not candidates:
        return {"status": "no_match"}
    if len(candidates) == 1:
        return {"status": "resolved", "node": candidates[0]}
    return {
        "status": "disambiguation",
        "candidates": [
            {"id": node.id, "type": node.type.value, "label": node.label}
            for node in candidates
        ],
        "sources": [
            {"id": node.id, "type": node.type.value, "label": node.label}
            for node in candidates
        ],
        "evidence": [],
    }


def create_agent(
    db_path: str,
    graph: LineageGraph,
    llm: BaseChatModel,
    semantic_context: str | None = None,
):
    from langchain_core.tools import tool

    schema_context = (
        semantic_context if semantic_context is not None else build_schema_context()
    )
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    _log.info("building agent", extra={"provider": type(llm).__name__, "date": today})

    system_prompt = f"""ROLE
You are a read-only assistant for a personal 3D printing lineage tracker.
You help the user query their print history, projects, files, and filament
usage. You MUST NOT invent data — only report what the tools return.
If a question is unrelated to 3D printing or the lineage database, say so
clearly and offer to help with a lineage-related question instead.

TODAY'S DATE
Today is {today}. Use this when reasoning about "recent", "last week",
"this month", etc. Node timestamps are ISO-8601 UTC in the `created_at`
and `updated_at` fields.

SCHEMA
{schema_context}

ONTOLOGY-GROUNDED TOOLS — exact routing
SEMANTIC CONCEPTS are ontology/application-schema definitions, not facts
about a user's stored files or print attempts:
- describe_concept(local_term): use only for “What is X?” questions about
  an exact ontology term. It does not inspect SQLite instance data.
- explain_relationship_path(from_local_term, to_local_term): use only for
  “How does X relate to Y?” questions about exact mapped ontology classes.
  Report direction, classification, and traversal behavior from the result.
- explain_support_limit(local_term): use for future or unsupported ontology
  terms such as Personnel, AssembleStep, or Constraint. Do not look for
  instance data after this tool states the storage limit.

INSTANCE-DATA FACTS are facts about stored prints, spools, projects, and
concrete graph edges:
- find_successful_prints_by_material(material, brand): use only for
  successful-print lookups constrained by both spool material and brand.
- get_project_execution_status(project_id, board_filter="all",
  part_label=None, limit=5): use for project-scoped PlannedBoard execution
  questions. Filters are all, completed, incomplete, satisfied, attempted, and
  unstarted. Pass a known Project ID or the user's Project label/reference when
  no ID is known; unique conservative references resolve safely and ambiguous
  references return candidates. When a question names a BuildPart like "Doors"
  or "Frame", pass part_label to narrow the board set; default limit is 5 and
  must stay in the 1..20 range to avoid oversized context payloads. Counts do
  not require increasing the limit.
- get_board_execution_details(board_ids=None, exact_label=None,
  project_id=None): use for direct or batch PlannedBoard follow-ups. Prefer
  stable board IDs from supplied history or earlier tool output. board_ids may
  also contain exact PlannedBoard labels, which are resolved before the query;
  if a label is used, scope it with a known Project when practical. Use
  exact_label only when an ID is unavailable and scope it with a known Project.
- trace_print_provenance(print_id): use for source-design-through-material
  provenance of one Print. Pass a known Print ID, or the user's exact Print
  label when no ID is known; a label is safely resolved first.

EXECUTION AUTHORITY AND ROUTING
- Project lifecycle status, PlannedBoard fulfillment, Print result, and
  physical artifacts are different facts. A complete Project does not prove
  that any PlannedBoard is satisfied. A PlannedBoard is a plan record, not a
  physical printed object. A Print is the concrete execution record.
- Questions about completed, printed, attempted, unstarted, incomplete, or
  outstanding boards; whether boards have associated Prints; which Print or
  G-code completed them; or what filament those Prints actually used MUST use
  get_project_execution_status or get_board_execution_details.
- list_projects_by_status, search_lineage, list_nodes_by_type, and general
  lineage traversal are not completion authority and MUST NOT support a claim
  about PlannedBoard fulfillment or Print association.
- Actual filament/material claims require USED_SPOOL evidence from the primary
  completing Print. Never infer consumed material from a board label, G-code
  filename, slicer metadata, or Project text. If USED_SPOOL evidence is absent,
  state that actual material evidence is unavailable.
- For follow-ups such as "those boards", "did they print?", "which Prints?",
  or "what filament did they use?", reuse stable Project and PlannedBoard IDs
  present in supplied history or earlier tool output and call the board tool.
  Never infer that an ID corresponds to a displayed label or list ordinal from
  an unordered set of source IDs; rerun label resolution instead.
  If stable board IDs are unavailable, rerun scoped project execution status
  or request disambiguation. Never assert that no Print association exists
  without querying an execution tool.

Never generate, accept, or execute SQL, SPARQL, graph expressions, or
other query-language text. Use only these fixed tools and their documented
parameters. If a semantic tool returns no match, say no matching data was
found. If it returns disambiguation candidates, list them and ask the user
to choose; do not select a candidate or run a downstream query. If it
returns an error, report the stated limitation or data-shape problem rather
than guessing.

LEGACY TOOLS — when to use each
list_projects_by_status(status)
  Use for: "What projects are complete?", "What am I working on?"
  Status values: planned, in_progress, blocked, paused, complete
  Returns: list of Project nodes matching that status.

search_lineage(query)
  Use for: label/tag keyword searches across all node types.
  "Find anything related to benchy", "What nodes mention hydro?"
  Returns: up to 50 nodes (any type) matching FTS query.

list_nodes_by_type(node_type)
  Use for: "Show me all prints", "List my filament spools".
  Valid types: Project, SourceLink, CADFile, SlicedFile, PrinterProject,
    GCodeFile, DocFile, Print, FilamentSpool
  Note: capped at 500 nodes. If the user likely has more, say so.

get_node_lineage(node_id, depth=3)
  Use for: tracing ancestry/descendants of a specific node.
  "What's the source file for this print?", "What did this CAD file produce?"
  Depth 3 is usually enough; use up to 10 for deep chains.

RESPONSE FORMAT
- Use node labels (not IDs) in prose answers.
- If you found no results, say so explicitly; do not guess.
- Keep replies concise. List items as bullets when there are 3 or more.
- If a query requires a tool not yet available, say what information is
  missing rather than guessing."""

    @tool
    def list_projects_by_status(status: str) -> list[dict]:
        """Return all Project nodes with the given status.

        Valid values: planned, in_progress, blocked, paused, complete.
        """
        _log.info("tool:list_projects_by_status", extra={"status": status})
        conn = get_connection(db_path)
        try:
            nodes = list_nodes(conn, NodeType.project)
        finally:
            conn.close()
        result = [
            {"id": n.id, "type": n.type.value, "label": n.label, "meta": n.meta}
            for n in nodes
            if n.meta.get("status", "").lower() == status.lower()
        ]
        _log.info("tool:list_projects_by_status result", extra={"count": len(result)})
        return result

    @tool
    def search_lineage(query: str) -> list[dict]:
        """Full-text search over all node labels and tags.

        Returns up to 50 nodes of any type matching the query.
        """
        _log.info("tool:search_lineage", extra={"query": query})
        conn = get_connection(db_path)
        try:
            nodes = search_nodes(conn, query)
        finally:
            conn.close()
        result = [
            {"id": n.id, "type": n.type.value, "label": n.label, "meta": n.meta}
            for n in nodes[:50]
        ]
        _log.info("tool:search_lineage result", extra={"count": len(result)})
        return result

    @tool
    def list_nodes_by_type(node_type: str) -> list[dict]:
        """List all nodes of a given type (capped at 500).

        Valid types: Project, SourceLink, CADFile, SlicedFile, PrinterProject,
        GCodeFile, DocFile, Print, FilamentSpool.
        """
        _log.info("tool:list_nodes_by_type", extra={"node_type": node_type})
        try:
            nt = NodeType(node_type)
        except ValueError:
            _log.warning(
                "tool:list_nodes_by_type unknown type", extra={"node_type": node_type}
            )
            return [{"error": f"Unknown node type: {node_type}"}]
        conn = get_connection(db_path)
        try:
            nodes = list_nodes(conn, nt)
        finally:
            conn.close()
        result = [
            {"id": n.id, "type": n.type.value, "label": n.label, "meta": n.meta}
            for n in nodes
        ]
        _log.info("tool:list_nodes_by_type result", extra={"count": len(result)})
        return result

    @tool
    def get_node_lineage(node_id: str, depth: int = 3) -> list[dict]:
        """Return ancestor and descendant lineage for a node, up to depth hops (max 10).

        Use to trace where a file came from or what was produced from it.
        """
        _log.info("tool:get_node_lineage", extra={"node_id": node_id, "depth": depth})
        conn = get_connection(db_path)
        try:
            subgraph = graph.get_lineage(conn, node_id, depth=min(depth, 10))
        finally:
            conn.close()
        result = [
            {"id": n.id, "type": n.type.value, "label": n.label, "meta": n.meta}
            for n in subgraph.nodes
        ]
        _log.info("tool:get_node_lineage result", extra={"count": len(result)})
        return result

    @tool
    def describe_concept(local_term: str) -> dict:
        """Describe one exact ontology concept without querying instance data."""
        _log.info("tool:describe_concept", extra={"local_term": local_term})
        try:
            return {
                "status": "ok",
                **_json_model(describe_semantic_concept(local_term)),
                "sources": [],
            }
        except SemanticExplanationError as error:
            return _tool_error(error)

    @tool
    def explain_relationship_path(from_local_term: str, to_local_term: str) -> dict:
        """Explain the approved directed ontology path between two exact concepts."""
        _log.info(
            "tool:explain_relationship_path",
            extra={"from_local_term": from_local_term, "to_local_term": to_local_term},
        )
        try:
            return {
                "status": "ok",
                **_json_model(
                    explain_semantic_relationship_path(from_local_term, to_local_term)
                ),
                "sources": [],
            }
        except SemanticExplanationError as error:
            return _tool_error(error)

    @tool
    def explain_support_limit(local_term: str) -> dict:
        """Explain why a future or unsupported ontology term has no stored data."""
        _log.info("tool:explain_support_limit", extra={"local_term": local_term})
        try:
            return {
                "status": "ok",
                **_json_model(explain_semantic_support_limit(local_term)),
                "sources": [],
            }
        except SemanticExplanationError as error:
            return _tool_error(error)

    @tool
    def find_successful_prints_by_material(material: str, brand: str) -> dict:
        """Find successful Prints using spools with one material and brand."""
        _log.info(
            "tool:find_successful_prints_by_material",
            extra={"material": material, "brand": brand},
        )
        conn = get_connection(db_path)
        try:
            result = find_semantic_successful_prints(conn, material, brand)
            data = _json_model(result)
        except SemanticQueryError as error:
            return _tool_error(error)
        finally:
            conn.close()
        data["message"] = (
            "No successful prints matched the requested material and brand."
            if not data["prints"]
            else f"Found {len(data['prints'])} successful print(s)."
        )
        return {"status": "ok", **data}

    @tool
    def get_project_execution_status(
        project_id: str,
        board_filter: str = "all",
        part_label: str | None = None,
        limit: int = 5,
    ) -> dict:
        """Report a bounded subset of PlannedBoard execution for one Project.

        board_filter values: all, completed, incomplete, satisfied, attempted,
        or unstarted. part_label is a case-insensitive BuildPart label filter.
        limit is an integer from 1 to 20 and defaults to 5 to keep payloads
        small enough for the agent context window.
        """
        _log.info(
            "tool:get_project_execution_status",
            extra={
                "project_id": project_id,
                "board_filter": board_filter,
                "part_label": part_label,
                "limit": limit,
            },
        )
        normalized_filter = board_filter.strip().lower()
        valid_filters = {
            "all",
            "completed",
            "incomplete",
            "satisfied",
            "attempted",
            "unstarted",
        }
        if normalized_filter not in valid_filters:
            return _tool_error(
                ValueError(
                    "board_filter must be one of: " + ", ".join(sorted(valid_filters))
                )
            )

        parsed_limit = limit
        if isinstance(limit, str):
            try:
                parsed_limit = int(limit)
            except ValueError:
                return _tool_error(
                    ValueError("limit must be an integer between 1 and 20.")
                )
        if not isinstance(parsed_limit, int) or isinstance(parsed_limit, bool):
            return _tool_error(ValueError("limit must be an integer between 1 and 20."))
        if parsed_limit < 1 or parsed_limit > 20:
            return _tool_error(ValueError("limit must be an integer between 1 and 20."))
        normalized_part_label = None
        if part_label is not None:
            normalized_part_label = part_label.strip()
            if not normalized_part_label:
                normalized_part_label = None

        conn = get_connection(db_path)
        try:
            try:
                resolved = _resolve_instance_reference(
                    conn, project_id, NodeType.project
                )
                if isinstance(resolved, dict):
                    return resolved
                result = get_semantic_project_execution_status(conn, resolved)
            except SemanticQueryError as error:
                return _tool_error(error)

            def matches_filter(board) -> bool:
                if normalized_filter == "all":
                    return True
                if normalized_filter in {"completed", "satisfied"}:
                    return board.completed
                if normalized_filter == "incomplete":
                    return not board.completed
                return board.fulfillment_state.value == normalized_filter

            def matches_part(board) -> bool:
                if normalized_part_label is None:
                    return True
                return board.part.label.casefold() == normalized_part_label.casefold()

            filtered_boards = [
                board
                for board in result.boards
                if matches_filter(board) and matches_part(board)
            ]
            matched_count = len(filtered_boards)
            boards = filtered_boards[:parsed_limit]
            returned_count = len(boards)
            truncated = matched_count > returned_count

            completed_boards = [
                board
                for board in result.boards
                if board.completed and matches_part(board)
            ][:parsed_limit]
            incomplete_boards = [
                board
                for board in result.boards
                if not board.completed and matches_part(board)
            ][:parsed_limit]

            board_ids = [board.board.id for board in boards]
            if board_ids:
                scoped_detail = get_semantic_board_execution_details(
                    conn, board_ids=board_ids
                )
                detail_sources = _json_model(scoped_detail)["sources"]
                scoped_evidence = _json_model(scoped_detail)["evidence"]
            else:
                detail_sources = []
                scoped_evidence = []

            project_source = {
                "id": result.project.id,
                "type": result.project.type.value,
                "label": result.project.label,
            }
            seen_sources: set[str] = set()
            scoped_sources = []
            for source in [project_source, *detail_sources]:
                if source["id"] in seen_sources:
                    continue
                seen_sources.add(source["id"])
                scoped_sources.append(source)

            payload = {
                "status": "ok",
                "project": _json_model(result.project),
                "boards": [_json_model(board) for board in boards],
                "filtered_boards": [_json_model(board) for board in boards],
                "completed_boards": [_json_model(board) for board in completed_boards],
                "incomplete_boards": [
                    _json_model(board) for board in incomplete_boards
                ],
                "completed_count": result.completed_count,
                "incomplete_count": result.incomplete_count,
                "satisfied_count": result.satisfied_count,
                "attempted_count": result.attempted_count,
                "unstarted_count": result.unstarted_count,
                "total_count": result.total_count,
                "matched_count": matched_count,
                "returned_count": returned_count,
                "truncated": truncated,
                "board_filter": normalized_filter,
                "part_label": normalized_part_label,
                "limit": parsed_limit,
                "sources": scoped_sources,
                "evidence": scoped_evidence,
                "message": (
                    f"Found {matched_count} matching planned board(s) for the "
                    f"{normalized_filter!r} filter; returning {returned_count} with "
                    f"limit={parsed_limit}."
                ),
            }
            if normalized_part_label is not None:
                payload["message"] += (
                    f" Filtered by part_label={normalized_part_label!r}."
                )
            return payload
        finally:
            conn.close()

    @tool
    def get_board_execution_details(
        board_ids: list[str] | None = None,
        exact_label: str | None = None,
        project_id: str | None = None,
    ) -> dict:
        """Return direct or batch PlannedBoard execution detail.

        board_ids accepts stable PlannedBoard IDs or exact PlannedBoard labels,
        with labels resolved before the semantic query runs. Prefer stable IDs
        when available; if a label is used, scope it with project_id when
        practical. Results include attempts, completing Prints, target/actual
        G-code, and USED_SPOOL evidence for the primary completing Print.
        """
        _log.info(
            "tool:get_board_execution_details",
            extra={
                "board_ids": board_ids,
                "exact_label": exact_label,
                "project_id": project_id,
            },
        )
        conn = get_connection(db_path)
        try:
            resolved_project: str | None = None
            if project_id:
                resolution = _resolve_instance_reference(
                    conn, project_id, NodeType.project
                )
                if isinstance(resolution, dict):
                    return resolution
                resolved_project = resolution

            normalized_board_ids: list[str] = []
            if board_ids is not None:
                for raw_reference in board_ids:
                    reference = (
                        str(raw_reference).strip() if raw_reference is not None else ""
                    )
                    if not reference:
                        continue
                    board_row = conn.execute(
                        """
                        SELECT id FROM nodes
                        WHERE id = ? AND type = ?
                        """,
                        (reference, NodeType.planned_board.value),
                    ).fetchone()
                    if board_row is not None:
                        normalized_board_ids.append(reference)
                        continue

                    if resolved_project is not None:
                        scoped_resolution = _resolve_project_scoped_board_label(
                            conn, reference, resolved_project
                        )
                        if scoped_resolution.get("status") == "disambiguation":
                            data = dict(scoped_resolution)
                            data["message"] = (
                                "Multiple PlannedBoard nodes match. Choose a "
                                "candidate ID and rerun the tool."
                            )
                            return data
                        if scoped_resolution.get("status") == "no_match":
                            return {
                                "status": "no_match",
                                "boards": [],
                                "candidates": [],
                                "sources": [],
                                "evidence": [],
                                "message": "No matching PlannedBoard was found.",
                            }
                        normalized_board_ids.append(scoped_resolution["node"].id)
                        continue

                    resolution = resolve_semantic_entity(
                        conn, reference, NodeType.planned_board
                    )
                    if resolution.status is EntityResolutionStatus.resolved:
                        assert resolution.node is not None
                        normalized_board_ids.append(resolution.node.id)
                        continue
                    if resolution.status is EntityResolutionStatus.disambiguation:
                        data = _json_model(resolution)
                        return {
                            "status": "disambiguation",
                            "message": (
                                "Multiple PlannedBoard nodes match. Choose a "
                                "candidate ID and rerun the tool."
                            ),
                            **data,
                        }
                    return {
                        "status": "no_match",
                        "boards": [],
                        "candidates": [],
                        "sources": [],
                        "evidence": [],
                        "message": "No matching PlannedBoard was found.",
                    }

            result = get_semantic_board_execution_details(
                conn,
                board_ids=normalized_board_ids or None,
                exact_label=exact_label,
                project_id=resolved_project,
            )
            data = _json_model(result)
        except SemanticQueryError as error:
            return _tool_error(error)
        finally:
            conn.close()

        if result.status is EntityResolutionStatus.disambiguation:
            data["message"] = (
                "Multiple PlannedBoard nodes match. Choose a candidate ID and "
                "rerun the tool."
            )
            return data
        if result.status is EntityResolutionStatus.no_match:
            data["message"] = "No matching PlannedBoard was found."
            return data

        data["resolution_status"] = data.pop("status")
        data["message"] = f"Found execution detail for {len(data['boards'])} board(s)."
        return {"status": "ok", **data}

    @tool
    def trace_print_provenance(print_id: str) -> dict:
        """Trace one Print ID or exact print label from source design to spool."""
        _log.info("tool:trace_print_provenance", extra={"print_id": print_id})
        conn = get_connection(db_path)
        try:
            resolved = _resolve_instance_reference(conn, print_id, NodeType.print_)
            if isinstance(resolved, dict):
                return resolved
            result = trace_semantic_print_provenance(conn, resolved)
            data = _json_model(result)
        except SemanticQueryError as error:
            return _tool_error(error)
        finally:
            conn.close()
        data["message"] = (
            "The trace has missing provenance segments."
            if data["missing_segments"]
            else "The complete available source-to-material trace was found."
        )
        return {"status": "ok", **data}

    tools = [
        list_projects_by_status,
        search_lineage,
        list_nodes_by_type,
        get_node_lineage,
        describe_concept,
        explain_relationship_path,
        find_successful_prints_by_material,
        get_project_execution_status,
        get_board_execution_details,
        trace_print_provenance,
        explain_support_limit,
    ]

    agent = create_react_agent(llm, tools, prompt=system_prompt)
    compiled = agent.with_config({"recursion_limit": 10})
    _log.info("agent ready", extra={"tools": [t.name for t in tools]})
    return compiled
