"""Fixed, read-only semantic queries over the lineage SQLite graph.

The service intentionally exposes typed methods instead of accepting SQL,
SPARQL, graph traversal expressions, or any other generated query text.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from enum import Enum

from pydantic import BaseModel, Field

from . import db
from .models import Edge, EdgeType, Node, NodeType
from .semantic_contract import (
    CLASS_MAPPINGS,
    DERIVED_RELATIONSHIP_RULES,
    EDGE_MAPPINGS_BY_IDENTITY,
    ONTOLOGY_IRI,
    ChatSource,
    EdgeIdentity,
    EvidenceKind,
    PlanFulfillmentState,
    SemanticEvidence,
    ontology_term_iri,
)


class SemanticQueryError(ValueError):
    """Base error for an invalid fixed semantic query request or graph shape."""


class EntityNotFoundError(SemanticQueryError):
    """Raised when an ID-backed semantic query refers to no stored node."""


class EntityTypeError(SemanticQueryError):
    """Raised when an ID-backed semantic query refers to the wrong node type."""


class StructuralAmbiguityError(SemanticQueryError):
    """Raised when a required semantic relationship has multiple values."""


class EntityResolutionStatus(str, Enum):
    resolved = "resolved"
    no_match = "no_match"
    disambiguation = "disambiguation"


class EntityResolution(BaseModel):
    """The explicit result of resolving a human-facing entity label."""

    status: EntityResolutionStatus
    node: Node | None = None
    candidates: list[ChatSource] = Field(default_factory=list)
    sources: list[ChatSource] = Field(default_factory=list)
    evidence: list[SemanticEvidence] = Field(default_factory=list)


class MaterialPrintLookup(BaseModel):
    """Successful print records and concrete material-use evidence."""

    prints: list[Node] = Field(default_factory=list)
    spools: list[Node] = Field(default_factory=list)
    used_spool_edges: list[Edge] = Field(default_factory=list)
    sources: list[ChatSource] = Field(default_factory=list)
    evidence: list[SemanticEvidence] = Field(default_factory=list)


class BoardExecutionStatus(BaseModel):
    """Observed execution state for one planned board."""

    part: Node
    board: Node
    target_gcode: Node | None = None
    actual_gcodes: list[Node] = Field(default_factory=list)
    fulfillment_state: PlanFulfillmentState
    completed: bool = False
    successful_print: Node | None = None
    attempts: list[Node] = Field(default_factory=list)
    completing_prints: list[Node] = Field(default_factory=list)
    primary_completing_print: Node | None = None
    primary_completing_print_spools: list[Node] = Field(default_factory=list)
    missing_segments: list[str] = Field(default_factory=list)


class ProjectExecutionStatus(BaseModel):
    """Execution evidence for every planned board of a project."""

    project: Node
    boards: list[BoardExecutionStatus] = Field(default_factory=list)
    completed_boards: list[BoardExecutionStatus] = Field(default_factory=list)
    incomplete_boards: list[BoardExecutionStatus] = Field(default_factory=list)
    completed_count: int = 0
    incomplete_count: int = 0
    satisfied_count: int = 0
    attempted_count: int = 0
    unstarted_count: int = 0
    total_count: int = 0
    sources: list[ChatSource] = Field(default_factory=list)
    evidence: list[SemanticEvidence] = Field(default_factory=list)


class BoardExecutionDetails(BaseModel):
    """Batch execution detail resolved by stable IDs or an exact board label."""

    status: EntityResolutionStatus
    boards: list[BoardExecutionStatus] = Field(default_factory=list)
    candidates: list[ChatSource] = Field(default_factory=list)
    sources: list[ChatSource] = Field(default_factory=list)
    evidence: list[SemanticEvidence] = Field(default_factory=list)


class ProvenanceSegment(BaseModel):
    """One expected source-to-material provenance segment."""

    label: str
    ontology_iri: str
    available: bool
    affected_node_id: str | None = Field(default=None, exclude=True)


class PrintProvenance(BaseModel):
    """Available source-to-material facts for a specific Print."""

    print: Node
    nodes: list[Node] = Field(default_factory=list)
    edges: list[Edge] = Field(default_factory=list)
    missing_segments: list[ProvenanceSegment] = Field(default_factory=list)
    sources: list[ChatSource] = Field(default_factory=list)
    evidence: list[SemanticEvidence] = Field(default_factory=list)


_CLASS_IRIS_BY_NODE_TYPE = {
    mapping.node_type: mapping.iri for mapping in CLASS_MAPPINGS.values()
}


def _node_sort_key(node: Node) -> tuple[str, str, str]:
    return (node.label.casefold(), node.type.value, node.id)


def _edge_sort_key(edge: Edge) -> tuple[str, str, str]:
    return (edge.from_id, edge.to_id, edge.id)


def _ordered_unique_nodes(nodes: Iterable[Node]) -> list[Node]:
    unique: dict[str, Node] = {}
    for node in nodes:
        unique.setdefault(node.id, node)
    return list(unique.values())


def _ordered_unique_edges(edges: Iterable[Edge]) -> list[Edge]:
    unique: dict[str, Edge] = {}
    for edge in edges:
        unique.setdefault(edge.id, edge)
    return sorted(unique.values(), key=_edge_sort_key)


def _sources(nodes: Iterable[Node]) -> list[ChatSource]:
    return [
        ChatSource(id=node.id, type=node.type.value, label=node.label)
        for node in _ordered_unique_nodes(nodes)
    ]


def _node_evidence(nodes: Iterable[Node]) -> list[SemanticEvidence]:
    return [
        SemanticEvidence(
            kind=EvidenceKind.instance_node,
            label=node.label,
            ontology_iri=_CLASS_IRIS_BY_NODE_TYPE[node.type],
            node_id=node.id,
        )
        for node in _ordered_unique_nodes(nodes)
    ]


def _edge_evidence(edge: Edge, from_node: Node, to_node: Node) -> SemanticEvidence:
    mapping = EDGE_MAPPINGS_BY_IDENTITY.get(
        EdgeIdentity(edge.edge_type, from_node.type, to_node.type)
    )
    return SemanticEvidence(
        kind=EvidenceKind.instance_edge,
        label=mapping.label if mapping is not None else edge.edge_type.value,
        ontology_iri=mapping.iri if mapping is not None else ONTOLOGY_IRI,
        edge_id=edge.id,
        from_node_id=edge.from_id,
        to_node_id=edge.to_id,
        edge_type=edge.edge_type,
    )


def _edge_evidence_for(
    conn: sqlite3.Connection, edges: Iterable[Edge]
) -> list[SemanticEvidence]:
    evidence: list[SemanticEvidence] = []
    for edge in _ordered_unique_edges(edges):
        try:
            from_node = db.get_node(conn, edge.from_id)
            to_node = db.get_node(conn, edge.to_id)
        except KeyError:
            continue
        evidence.append(_edge_evidence(edge, from_node, to_node))
    return evidence


def _missing_evidence(segment: ProvenanceSegment) -> SemanticEvidence:
    return SemanticEvidence(
        kind=EvidenceKind.ontology,
        label=f"Missing: {segment.label}",
        ontology_iri=segment.ontology_iri,
        node_id=segment.affected_node_id,
    )


def _completion_evidence(
    statuses: Iterable[BoardExecutionStatus],
) -> list[SemanticEvidence]:
    rule = DERIVED_RELATIONSHIP_RULES["planned_board_fulfillment"]
    pairs = {
        (status.board.id, print_node.id): (status.board, print_node)
        for status in statuses
        for print_node in status.completing_prints
    }
    evidence: list[SemanticEvidence] = []
    for board, print_node in sorted(
        pairs.values(),
        key=lambda pair: (
            pair[0].label.casefold(),
            pair[0].id,
            pair[1].created_at.isoformat(),
            pair[1].id,
        ),
    ):
        evidence.extend(
            (
                SemanticEvidence(
                    kind=EvidenceKind.instance_edge,
                    label=f"{print_node.label} completes plan {board.label}",
                    ontology_iri=rule.iri,
                    from_node_id=print_node.id,
                    to_node_id=board.id,
                ),
                SemanticEvidence(
                    kind=EvidenceKind.instance_edge,
                    label=f"{board.label} completed by {print_node.label}",
                    ontology_iri=ontology_term_iri(rule.inverse_local_term),
                    from_node_id=board.id,
                    to_node_id=print_node.id,
                ),
            )
        )
    return evidence


class SemanticQueryService:
    """Expose only fixed, deterministic, read-only semantic data access."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def resolve_entity(
        self, label: str, expected_type: NodeType | None = None
    ) -> EntityResolution:
        """Resolve an exact label or return explicit disambiguation candidates."""
        normalized_label = label.strip()
        if not normalized_label:
            return EntityResolution(status=EntityResolutionStatus.no_match)

        if expected_type is not None:
            rows = self._conn.execute(
                """
                SELECT id FROM nodes
                WHERE label = ? COLLATE NOCASE AND type = ?
                ORDER BY lower(label), type, id
                """,
                (normalized_label, expected_type.value),
            ).fetchall()
        else:
            rows = self._conn.execute(
                """
                SELECT id FROM nodes
                WHERE label = ? COLLATE NOCASE
                ORDER BY lower(label), type, id
                """,
                (normalized_label,),
            ).fetchall()
        nodes = [db.get_node(self._conn, row["id"]) for row in rows]
        candidates = _sources(nodes)
        evidence = _node_evidence(nodes)
        if not nodes:
            return EntityResolution(status=EntityResolutionStatus.no_match)
        if len(nodes) == 1:
            return EntityResolution(
                status=EntityResolutionStatus.resolved,
                node=nodes[0],
                candidates=candidates,
                sources=candidates,
                evidence=evidence,
            )
        return EntityResolution(
            status=EntityResolutionStatus.disambiguation,
            candidates=candidates,
            sources=candidates,
            evidence=evidence,
        )

    def find_successful_prints_by_material(
        self, material: str, brand: str
    ) -> MaterialPrintLookup:
        """Find only success-result Prints joined to matching used spools."""
        rows = self._conn.execute(
            """
            SELECT p.id AS print_id, s.id AS spool_id, e.id AS edge_id
            FROM nodes AS p
            JOIN edges AS e
              ON e.from_id = p.id AND e.edge_type = ?
            JOIN nodes AS s
              ON s.id = e.to_id
            WHERE p.type = ?
              AND s.type = ?
              AND lower(COALESCE(json_extract(p.meta, '$.result'), '')) = ?
              AND lower(COALESCE(json_extract(s.meta, '$.material'), '')) = lower(?)
              AND lower(COALESCE(json_extract(s.meta, '$.brand'), '')) = lower(?)
            ORDER BY lower(p.label), p.id, lower(s.label), s.id, e.id
            """,
            (
                EdgeType.used_spool.value,
                NodeType.print_.value,
                NodeType.filament_spool.value,
                "success",
                material.strip(),
                brand.strip(),
            ),
        ).fetchall()
        prints = _ordered_unique_nodes(
            db.get_node(self._conn, row["print_id"]) for row in rows
        )
        spools = _ordered_unique_nodes(
            db.get_node(self._conn, row["spool_id"]) for row in rows
        )
        edges = _ordered_unique_edges(
            db.get_edge(self._conn, row["edge_id"]) for row in rows
        )
        nodes = [*prints, *spools]
        return MaterialPrintLookup(
            prints=prints,
            spools=spools,
            used_spool_edges=edges,
            sources=_sources(nodes),
            evidence=[*_node_evidence(nodes), *_edge_evidence_for(self._conn, edges)],
        )

    def get_project_execution_status(self, project_id: str) -> ProjectExecutionStatus:
        """Return plan status using the result-sensitive target-match invariant."""
        project = self._require_type(project_id, NodeType.project)
        parts = self._project_parts(project)
        boards: list[BoardExecutionStatus] = []
        used_nodes: list[Node] = [project]
        used_edges: list[Edge] = []

        for part in parts:
            used_nodes.append(part)
            part_owner = self._exactly_one(
                db.get_edges(
                    self._conn, from_id=part.id, edge_type=EdgeType.realized_by
                ),
                "BuildPart REALIZED_BY",
            )
            if part_owner is not None:
                used_edges.append(part_owner)
            for board_edge in self._part_board_edges(part):
                board = self._require_type(board_edge.to_id, NodeType.planned_board)
                used_nodes.append(board)
                used_edges.append(board_edge)
                status, status_nodes, status_edges = self._board_execution_status(
                    part, board
                )
                boards.append(status)
                used_nodes.extend(status_nodes)
                used_edges.extend(status_edges)

        nodes = _ordered_unique_nodes(used_nodes)
        edges = _ordered_unique_edges(used_edges)
        completed_boards = [board for board in boards if board.completed]
        incomplete_boards = [board for board in boards if not board.completed]
        return ProjectExecutionStatus(
            project=project,
            boards=boards,
            completed_boards=completed_boards,
            incomplete_boards=incomplete_boards,
            completed_count=len(completed_boards),
            incomplete_count=len(incomplete_boards),
            satisfied_count=len(completed_boards),
            attempted_count=sum(
                board.fulfillment_state == PlanFulfillmentState.attempted
                for board in boards
            ),
            unstarted_count=sum(
                board.fulfillment_state == PlanFulfillmentState.unstarted
                for board in boards
            ),
            total_count=len(boards),
            sources=_sources(nodes),
            evidence=[
                *_node_evidence(nodes),
                *_edge_evidence_for(self._conn, edges),
                *_completion_evidence(boards),
            ],
        )

    def get_board_execution_details(
        self,
        *,
        board_ids: Iterable[str] | None = None,
        exact_label: str | None = None,
        project_id: str | None = None,
    ) -> BoardExecutionDetails:
        """Return fixed board execution details with explicit disambiguation."""
        requested_ids = list(dict.fromkeys(board_ids or ()))
        label = exact_label.strip() if exact_label is not None else None
        if not requested_ids and not label:
            raise SemanticQueryError("Provide board_ids and/or exact_label")

        project = (
            self._require_type(project_id, NodeType.project) if project_id else None
        )
        selected: list[tuple[Node, Node]] = []
        candidates: list[Node] = []

        for board_id in requested_ids:
            board = self._require_type(board_id, NodeType.planned_board)
            part, owner = self._board_owner(board)
            if project is not None and owner.id != project.id:
                raise EntityNotFoundError(
                    f"PlannedBoard is not part of Project {project.id}: {board.id}"
                )
            selected.append((part, board))

        if label:
            rows = self._conn.execute(
                """
                SELECT id FROM nodes
                WHERE type = ? AND label = ? COLLATE NOCASE
                ORDER BY lower(label), id
                """,
                (NodeType.planned_board.value, label),
            ).fetchall()
            for row in rows:
                board = self._require_type(row["id"], NodeType.planned_board)
                part, owner = self._board_owner(board)
                if project is None or owner.id == project.id:
                    candidates.append(board)
            if len(candidates) > 1:
                return BoardExecutionDetails(
                    status=EntityResolutionStatus.disambiguation,
                    candidates=_sources(candidates),
                    sources=_sources(candidates),
                    evidence=_node_evidence(candidates),
                )
            if not candidates and not selected:
                return BoardExecutionDetails(status=EntityResolutionStatus.no_match)
            if candidates:
                board = candidates[0]
                part, _ = self._board_owner(board)
                selected.append((part, board))

        selected_by_id = {board.id: (part, board) for part, board in selected}
        statuses: list[BoardExecutionStatus] = []
        used_nodes: list[Node] = [project] if project is not None else []
        used_edges: list[Edge] = []
        for part, board in sorted(
            selected_by_id.values(), key=lambda pair: _node_sort_key(pair[1])
        ):
            board_owner_edge = self._exactly_one(
                db.get_edges(
                    self._conn,
                    to_id=board.id,
                    edge_type=EdgeType.requires_board,
                ),
                "PlannedBoard REQUIRES_BOARD",
            )
            if board_owner_edge is not None:
                used_edges.append(board_owner_edge)
            part_owner_edge = self._exactly_one(
                db.get_edges(
                    self._conn,
                    from_id=part.id,
                    edge_type=EdgeType.realized_by,
                ),
                "BuildPart REALIZED_BY",
            )
            if part_owner_edge is not None:
                used_edges.append(part_owner_edge)

            status, status_nodes, status_edges = self._board_execution_status(
                part, board
            )
            statuses.append(status)
            used_nodes.extend(status_nodes)
            used_edges.extend(status_edges)

        nodes = _ordered_unique_nodes(used_nodes)
        edges = _ordered_unique_edges(used_edges)
        return BoardExecutionDetails(
            status=EntityResolutionStatus.resolved,
            boards=statuses,
            sources=_sources(nodes),
            evidence=[
                *_node_evidence(nodes),
                *_edge_evidence_for(self._conn, edges),
                *_completion_evidence(statuses),
            ],
        )

    def trace_print_provenance(self, print_id: str) -> PrintProvenance:
        """Trace the fixed source-to-material path without inferring missing links."""
        print_node = self._require_type(print_id, NodeType.print_)
        nodes: list[Node] = [print_node]
        edges: list[Edge] = []
        missing: list[ProvenanceSegment] = []

        gcode_edges = self._typed_edges_to(
            print_node.id, EdgeType.printed_as, NodeType.gcode_file
        )
        if not gcode_edges:
            missing.append(self._missing_segment("printedAs"))
        for edge in gcode_edges:
            gcode = db.get_node(self._conn, edge.from_id)
            nodes.append(gcode)
            edges.append(edge)

        sliced_edges: list[Edge] = []
        for gcode_edge in gcode_edges:
            sliced_edges.extend(
                self._typed_edges_to(
                    gcode_edge.from_id, EdgeType.exported_to, NodeType.sliced_file
                )
            )
        if not sliced_edges:
            missing.append(self._missing_segment("exportedTo"))
        for edge in _ordered_unique_edges(sliced_edges):
            sliced = db.get_node(self._conn, edge.from_id)
            nodes.append(sliced)
            edges.append(edge)

        cad_edges: list[Edge] = []
        for sliced_edge in sliced_edges:
            cad_edges.extend(
                self._typed_edges_to(
                    sliced_edge.from_id, EdgeType.sliced_to, NodeType.cad_file
                )
            )
        if not cad_edges:
            missing.append(self._missing_segment("slicedTo"))
        for edge in _ordered_unique_edges(cad_edges):
            cad = db.get_node(self._conn, edge.from_id)
            nodes.append(cad)
            edges.append(edge)

        source_edges: list[Edge] = []
        cad_ids = list(
            dict.fromkeys(edge.from_id for edge in _ordered_unique_edges(cad_edges))
        )
        if not cad_ids:
            missing.append(
                ProvenanceSegment(
                    label="SourceLink --SPAWNED--> CADFile or "
                    "CADFile --DERIVED_FROM--> SourceLink",
                    ontology_iri=ontology_term_iri("spawned"),
                    available=False,
                )
            )
        for cad_id in cad_ids:
            cad_source_edges = [
                *self._typed_edges_to(cad_id, EdgeType.spawned, NodeType.source_link),
                *self._typed_edges_from(
                    cad_id, EdgeType.derived_from, NodeType.source_link
                ),
            ]
            if not cad_source_edges:
                missing.append(
                    ProvenanceSegment(
                        label="SourceLink --SPAWNED--> CADFile or "
                        "CADFile --DERIVED_FROM--> SourceLink",
                        ontology_iri=ontology_term_iri("spawned"),
                        available=False,
                        affected_node_id=cad_id,
                    )
                )
            source_edges.extend(cad_source_edges)
        for edge in _ordered_unique_edges(source_edges):
            source_id = (
                edge.from_id
                if db.get_node(self._conn, edge.from_id).type == NodeType.source_link
                else edge.to_id
            )
            nodes.append(db.get_node(self._conn, source_id))
            edges.append(edge)

        spool_edges = self._typed_edges_from(
            print_node.id, EdgeType.used_spool, NodeType.filament_spool
        )
        if not spool_edges:
            missing.append(self._missing_segment("usedSpool"))
        for edge in spool_edges:
            nodes.append(db.get_node(self._conn, edge.to_id))
            edges.append(edge)

        unique_nodes = _ordered_unique_nodes(nodes)
        unique_edges = _ordered_unique_edges(edges)
        return PrintProvenance(
            print=print_node,
            nodes=unique_nodes,
            edges=unique_edges,
            missing_segments=missing,
            sources=_sources(unique_nodes),
            evidence=[
                *_node_evidence(unique_nodes),
                *_edge_evidence_for(self._conn, unique_edges),
                *(_missing_evidence(segment) for segment in missing),
            ],
        )

    def _require_type(self, node_id: str, expected_type: NodeType) -> Node:
        try:
            node = db.get_node(self._conn, node_id)
        except KeyError as exc:
            raise EntityNotFoundError(f"Node not found: {node_id}") from exc
        if node.type != expected_type:
            raise EntityTypeError(
                f"Expected {expected_type.value} node: {node_id}; "
                f"found {node.type.value}"
            )
        return node

    def _project_parts(self, project: Node) -> list[Node]:
        parts: list[Node] = []
        for edge in db.get_edges(
            self._conn, to_id=project.id, edge_type=EdgeType.realized_by
        ):
            try:
                part = db.get_node(self._conn, edge.from_id)
            except KeyError:
                continue
            if part.type != NodeType.build_part:
                continue
            owners = db.get_edges(
                self._conn, from_id=part.id, edge_type=EdgeType.realized_by
            )
            self._exactly_one(owners, "BuildPart REALIZED_BY")
            parts.append(part)
        return sorted(_ordered_unique_nodes(parts), key=_node_sort_key)

    def _part_board_edges(self, part: Node) -> list[Edge]:
        board_edges = []
        for edge in db.get_edges(
            self._conn, from_id=part.id, edge_type=EdgeType.requires_board
        ):
            try:
                board = db.get_node(self._conn, edge.to_id)
            except KeyError:
                continue
            if board.type == NodeType.planned_board:
                board_edges.append(edge)
        board_ids: set[str] = set()
        sequences: set[int] = set()
        for edge in board_edges:
            if edge.to_id in board_ids:
                raise StructuralAmbiguityError(
                    "Ambiguous BuildPart REQUIRES_BOARD relationship"
                )
            board_ids.add(edge.to_id)
            board = self._require_type(edge.to_id, NodeType.planned_board)
            if (
                len(
                    db.get_edges(
                        self._conn, to_id=board.id, edge_type=EdgeType.requires_board
                    )
                )
                != 1
            ):
                raise StructuralAmbiguityError(
                    "Ambiguous PlannedBoard REQUIRES_BOARD relationship"
                )
            sequence = edge.props.get("sequence")
            if (
                isinstance(sequence, bool)
                or not isinstance(sequence, int)
                or sequence < 1
                or sequence in sequences
            ):
                raise StructuralAmbiguityError(
                    "Ambiguous BuildPart REQUIRES_BOARD sequence"
                )
            sequences.add(sequence)
        return sorted(board_edges, key=lambda edge: (edge.props["sequence"], edge.id))

    def _board_execution_status(
        self,
        part: Node,
        board: Node,
    ) -> tuple[BoardExecutionStatus, list[Node], list[Edge]]:
        used_nodes: list[Node] = [part, board]
        used_edges: list[Edge] = []
        target_edge = self._exactly_one(
            db.get_edges(self._conn, from_id=board.id, edge_type=EdgeType.targets),
            "PlannedBoard TARGETS",
        )
        target_gcode: Node | None = None
        missing: list[str] = []
        if target_edge is None:
            missing.append("PlannedBoard --TARGETS--> GCodeFile")
        else:
            target_gcode = self._require_type(target_edge.to_id, NodeType.gcode_file)
            used_nodes.append(target_gcode)
            used_edges.append(target_edge)

        attempt_edges = db.get_edges(
            self._conn, to_id=board.id, edge_type=EdgeType.satisfies_plan
        )
        attempts: list[Node] = []
        actual_gcodes: list[Node] = []
        matching_successes: list[Node] = []
        for satisfy_edge in attempt_edges:
            try:
                attempt = db.get_node(self._conn, satisfy_edge.from_id)
            except KeyError:
                continue
            if attempt.type != NodeType.print_:
                continue
            if (
                len(
                    db.get_edges(
                        self._conn,
                        from_id=attempt.id,
                        edge_type=EdgeType.satisfies_plan,
                    )
                )
                != 1
            ):
                raise StructuralAmbiguityError(
                    "Ambiguous Print SATISFIES_PLAN relationship"
                )
            attempts.append(attempt)
            used_nodes.append(attempt)
            used_edges.append(satisfy_edge)

            execution_edge = self._exactly_one(
                db.get_edges(
                    self._conn, to_id=attempt.id, edge_type=EdgeType.printed_as
                ),
                "Print PRINTED_AS",
            )
            if execution_edge is None:
                continue
            execution_source = self._require_type(
                execution_edge.from_id, NodeType.gcode_file
            )
            actual_gcodes.append(execution_source)
            used_nodes.append(execution_source)
            used_edges.append(execution_edge)
            if (
                target_gcode is not None
                and attempt.meta.get("result") == "success"
                and execution_source.id == target_gcode.id
            ):
                matching_successes.append(attempt)

        if not attempts:
            missing.append("Print --SATISFIES_PLAN--> PlannedBoard")
        elif not any(
            db.get_edges(self._conn, to_id=attempt.id, edge_type=EdgeType.printed_as)
            for attempt in attempts
        ):
            missing.append("GCodeFile --PRINTED_AS--> Print")

        attempts = sorted(_ordered_unique_nodes(attempts), key=_node_sort_key)
        actual_gcodes = sorted(_ordered_unique_nodes(actual_gcodes), key=_node_sort_key)
        matching_successes.sort(key=lambda node: (node.created_at.isoformat(), node.id))
        primary_completing_print = matching_successes[0] if matching_successes else None
        spools: list[Node] = []
        if primary_completing_print is not None:
            spool_edges = self._typed_edges_from(
                primary_completing_print.id,
                EdgeType.used_spool,
                NodeType.filament_spool,
            )
            for edge in spool_edges:
                spools.append(self._require_type(edge.to_id, NodeType.filament_spool))
                used_edges.append(edge)
            used_nodes.extend(spools)
            if not spool_edges:
                missing.append("Print --USED_SPOOL--> FilamentSpool")

        if primary_completing_print is not None:
            fulfillment_state = PlanFulfillmentState.satisfied
        elif attempts:
            fulfillment_state = PlanFulfillmentState.attempted
        else:
            fulfillment_state = PlanFulfillmentState.unstarted

        status = BoardExecutionStatus(
            part=part,
            board=board,
            target_gcode=target_gcode,
            actual_gcodes=actual_gcodes,
            fulfillment_state=fulfillment_state,
            completed=primary_completing_print is not None,
            successful_print=primary_completing_print,
            attempts=attempts,
            completing_prints=matching_successes,
            primary_completing_print=primary_completing_print,
            primary_completing_print_spools=sorted(
                _ordered_unique_nodes(spools), key=_node_sort_key
            ),
            missing_segments=missing,
        )
        return status, used_nodes, used_edges

    def _board_owner(self, board: Node) -> tuple[Node, Node]:
        owner_edge = self._exactly_one(
            db.get_edges(self._conn, to_id=board.id, edge_type=EdgeType.requires_board),
            "PlannedBoard REQUIRES_BOARD",
        )
        if owner_edge is None:
            raise EntityNotFoundError(
                f"PlannedBoard has no owning BuildPart: {board.id}"
            )
        part = self._require_type(owner_edge.from_id, NodeType.build_part)
        project_edge = self._exactly_one(
            db.get_edges(self._conn, from_id=part.id, edge_type=EdgeType.realized_by),
            "BuildPart REALIZED_BY",
        )
        if project_edge is None:
            raise EntityNotFoundError(f"BuildPart has no owning Project: {part.id}")
        project = self._require_type(project_edge.to_id, NodeType.project)
        return part, project

    def _typed_edges_to(
        self, to_id: str, edge_type: EdgeType, expected_from: NodeType
    ) -> list[Edge]:
        edges = db.get_edges(self._conn, to_id=to_id, edge_type=edge_type)
        return sorted(
            [edge for edge in edges if self._node_is_type(edge.from_id, expected_from)],
            key=_edge_sort_key,
        )

    def _typed_edges_from(
        self, from_id: str, edge_type: EdgeType, expected_to: NodeType
    ) -> list[Edge]:
        edges = db.get_edges(self._conn, from_id=from_id, edge_type=edge_type)
        return sorted(
            [edge for edge in edges if self._node_is_type(edge.to_id, expected_to)],
            key=_edge_sort_key,
        )

    def _node_is_type(self, node_id: str, node_type: NodeType) -> bool:
        try:
            return db.get_node(self._conn, node_id).type == node_type
        except KeyError:
            return False

    @staticmethod
    def _exactly_one(edges: list[Edge], relationship: str) -> Edge | None:
        if len(edges) > 1:
            raise StructuralAmbiguityError(f"Ambiguous {relationship} relationship")
        return edges[0] if edges else None

    @staticmethod
    def _missing_segment(local_term: str) -> ProvenanceSegment:
        labels = {
            "printedAs": "GCodeFile --PRINTED_AS--> Print",
            "exportedTo": "SlicedFile --EXPORTED_TO--> GCodeFile",
            "slicedTo": "CADFile --SLICED_TO--> SlicedFile",
            "usedSpool": "Print --USED_SPOOL--> FilamentSpool",
        }
        return ProvenanceSegment(
            label=labels[local_term],
            ontology_iri=ontology_term_iri(local_term),
            available=False,
        )


def resolve_entity(
    conn: sqlite3.Connection, label: str, expected_type: NodeType | None = None
) -> EntityResolution:
    """Resolve a label through the fixed semantic service."""
    return SemanticQueryService(conn).resolve_entity(label, expected_type)


def find_successful_prints_by_material(
    conn: sqlite3.Connection, material: str, brand: str
) -> MaterialPrintLookup:
    """Run the fixed material and brand semantic lookup."""
    return SemanticQueryService(conn).find_successful_prints_by_material(
        material, brand
    )


def get_project_execution_status(
    conn: sqlite3.Connection, project_id: str
) -> ProjectExecutionStatus:
    """Run the fixed planned-board execution-status query."""
    return SemanticQueryService(conn).get_project_execution_status(project_id)


def get_board_execution_details(
    conn: sqlite3.Connection,
    *,
    board_ids: Iterable[str] | None = None,
    exact_label: str | None = None,
    project_id: str | None = None,
) -> BoardExecutionDetails:
    """Run the fixed batch planned-board execution-detail query."""
    return SemanticQueryService(conn).get_board_execution_details(
        board_ids=board_ids,
        exact_label=exact_label,
        project_id=project_id,
    )


def trace_print_provenance(conn: sqlite3.Connection, print_id: str) -> PrintProvenance:
    """Run the fixed print provenance trace."""
    return SemanticQueryService(conn).trace_print_provenance(print_id)
