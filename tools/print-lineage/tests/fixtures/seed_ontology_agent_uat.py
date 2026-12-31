"""Deterministic UAT data for ontology-agent stories and board fulfillment.

The accepted question matrix lives in
``openspec/changes/add-ontology-grounded-agent/user-stories.md``.  This seed
deliberately includes completed, failed, partial, target-mismatched, and
unstarted board executions, plus missing-spool, multiple-success,
duplicate-label, and misleading-filename cases. Structural ambiguity is kept
in a separate seed so it cannot poison the main happy-path Project.
"""

from __future__ import annotations

import sqlite3

from lineage.db import add_edge, upsert_node
from lineage.models import EdgeCreate, EdgeType, NodeCreate, NodeType


def seed_ontology_agent_uat(conn: sqlite3.Connection) -> dict[str, str]:
    """Insert the fixed ontology-agent UAT graph and return its node identifiers."""

    def node(
        node_type: NodeType, label: str, meta: dict[str, object] | None = None
    ) -> str:
        return upsert_node(
            conn,
            NodeCreate(type=node_type, label=label, meta=meta or {}),
        ).id

    def edge(
        from_key: str,
        to_key: str,
        edge_type: EdgeType,
        **props: object,
    ) -> None:
        add_edge(
            conn,
            EdgeCreate(
                from_id=ids[from_key],
                to_id=ids[to_key],
                edge_type=edge_type,
                props=props,
            ),
        )

    ids: dict[str, str] = {}

    ids["hydro_tower_project"] = node(
        NodeType.project,
        "Hydro Tower",
        {"status": "in_progress", "description": "Ontology UAT build plan"},
    )
    ids["egeloo_pla_spool"] = node(
        NodeType.filament_spool,
        "Egeloo PLA Black",
        {"brand": "Egeloo", "material": "PLA", "color": "Black"},
    )
    ids["other_pla_spool"] = node(
        NodeType.filament_spool,
        "Other PLA White",
        {"brand": "Other", "material": "PLA", "color": "White"},
    )
    ids["egeloo_petg_spool"] = node(
        NodeType.filament_spool,
        "Egeloo PETG Grey",
        {"brand": "Egeloo", "material": "PETG", "color": "Grey"},
    )

    ids["tower_source"] = node(
        NodeType.source_link,
        "Tower base source design",
        {"title": "Tower base source design", "site": "Printables"},
    )
    ids["tower_cad"] = node(
        NodeType.cad_file,
        "Tower base v1.FCStd",
        {"format": ".FCStd", "software": "FreeCAD"},
    )
    ids["tower_sliced"] = node(
        NodeType.sliced_file,
        "Tower base v1.3mf",
        {"format": ".3mf", "slicer": "OrcaSlicer"},
    )
    ids["tower_base_target"] = node(
        NodeType.gcode_file,
        "Tower base PETG misleading filename.gcode",
        {"format": ".gcode", "filament_material": "PETG"},
    )
    ids["tower_base_print"] = node(
        NodeType.print_,
        "Tower base v1",
        {"date": "2026-10-01", "result": "success"},
    )

    edge("tower_source", "tower_cad", EdgeType.spawned)
    edge("tower_cad", "tower_sliced", EdgeType.sliced_to)
    edge("tower_sliced", "tower_base_target", EdgeType.exported_to)
    edge("tower_base_target", "tower_base_print", EdgeType.printed_as)
    edge("tower_base_print", "egeloo_pla_spool", EdgeType.used_spool)

    _seed_board(
        ids,
        node,
        edge,
        key="base",
        target_key="tower_base_target",
        attempt_key="tower_base_print",
        result="success",
        execution_already_linked=True,
    )

    _seed_board(
        ids,
        node,
        edge,
        key="failed",
        result="fail",
    )
    _seed_board(
        ids,
        node,
        edge,
        key="partial",
        result="partial",
    )
    _seed_board(
        ids,
        node,
        edge,
        key="mismatched",
        result="success",
        mismatched_target=True,
    )
    _seed_board(ids, node, edge, key="unstarted")
    _seed_board(
        ids,
        node,
        edge,
        key="missing_spool",
        result="success",
    )
    _seed_board(
        ids,
        node,
        edge,
        key="multiple_success",
        result="success",
    )
    ids["multiple_success_later_print"] = node(
        NodeType.print_,
        "Hydro Tower multiple success later print",
        {"date": "2026-10-07", "result": "success"},
    )
    edge(
        "multiple_success_target",
        "multiple_success_later_print",
        EdgeType.printed_as,
    )
    edge(
        "multiple_success_later_print",
        "multiple_success_board",
        EdgeType.satisfies_plan,
    )
    edge(
        "multiple_success_print",
        "egeloo_petg_spool",
        EdgeType.used_spool,
    )
    edge(
        "multiple_success_later_print",
        "other_pla_spool",
        EdgeType.used_spool,
    )
    conn.execute(
        "UPDATE nodes SET created_at = ? WHERE id = ?",
        ("2026-10-05T00:00:00.000000", ids["multiple_success_print"]),
    )
    conn.execute(
        "UPDATE nodes SET created_at = ? WHERE id = ?",
        ("2026-10-07T00:00:00.000000", ids["multiple_success_later_print"]),
    )

    ids["duplicate_project"] = node(
        NodeType.project,
        "Hydro Tower Archive",
        {"status": "complete", "description": "Duplicate-label scope fixture"},
    )
    _seed_board(
        ids,
        node,
        edge,
        key="duplicate",
        project_key="duplicate_project",
        board_label="Hydro Tower base board",
        result="success",
    )

    ids["failed_egeloo_pla_print"] = node(
        NodeType.print_,
        "Failed Egeloo PLA calibration",
        {"date": "2026-10-02", "result": "fail"},
    )
    ids["other_brand_pla_print"] = node(
        NodeType.print_,
        "Other brand PLA calibration",
        {"date": "2026-10-03", "result": "success"},
    )
    ids["egeloo_petg_print"] = node(
        NodeType.print_,
        "Egeloo PETG calibration",
        {"date": "2026-10-04", "result": "success"},
    )
    edge(
        "failed_egeloo_pla_print",
        "egeloo_pla_spool",
        EdgeType.used_spool,
    )
    edge("other_brand_pla_print", "other_pla_spool", EdgeType.used_spool)
    edge("egeloo_petg_print", "egeloo_petg_spool", EdgeType.used_spool)

    return ids


def seed_ontology_agent_structural_ambiguity(
    conn: sqlite3.Connection,
) -> dict[str, str]:
    """Insert an isolated Project with an ambiguously targeted board."""

    def node(node_type: NodeType, label: str) -> str:
        return upsert_node(conn, NodeCreate(type=node_type, label=label)).id

    ids = {
        "project": node(NodeType.project, "Ambiguous fulfillment project"),
        "part": node(NodeType.build_part, "Ambiguous fulfillment part"),
        "board": node(NodeType.planned_board, "Ambiguous fulfillment board"),
        "first_target": node(NodeType.gcode_file, "ambiguous-first.gcode"),
        "second_target": node(NodeType.gcode_file, "ambiguous-second.gcode"),
    }
    for from_key, to_key, edge_type, props in (
        ("part", "project", EdgeType.realized_by, {}),
        ("part", "board", EdgeType.requires_board, {"sequence": 1}),
        ("board", "first_target", EdgeType.targets, {}),
        ("board", "second_target", EdgeType.targets, {}),
    ):
        add_edge(
            conn,
            EdgeCreate(
                from_id=ids[from_key],
                to_id=ids[to_key],
                edge_type=edge_type,
                props=props,
            ),
        )
    return ids


def _seed_board(
    ids: dict[str, str],
    node,
    edge,
    *,
    key: str,
    target_key: str | None = None,
    attempt_key: str | None = None,
    result: str | None = None,
    mismatched_target: bool = False,
    execution_already_linked: bool = False,
    project_key: str = "hydro_tower_project",
    board_label: str | None = None,
) -> None:
    """Add one plan branch with its optional observed attempt."""
    title = f"Hydro Tower {key}"
    part_key = f"{key}_part"
    board_key = f"{key}_board"
    target_key = target_key or f"{key}_target"
    ids[part_key] = node(NodeType.build_part, f"{title} part")
    ids[board_key] = node(
        NodeType.planned_board,
        board_label or f"{title} board",
    )
    if target_key not in ids:
        ids[target_key] = node(NodeType.gcode_file, f"{title} target.gcode")

    edge(part_key, project_key, EdgeType.realized_by)
    edge(part_key, board_key, EdgeType.requires_board, sequence=1)
    edge(board_key, target_key, EdgeType.targets)

    if result is None:
        return

    attempt_key = attempt_key or f"{key}_print"
    if attempt_key not in ids:
        ids[attempt_key] = node(
            NodeType.print_,
            f"{title} attempt",
            {"date": "2026-10-05", "result": result},
        )
    execution_key = target_key
    if mismatched_target:
        execution_key = f"{key}_actual_gcode"
        ids[execution_key] = node(
            NodeType.gcode_file,
            f"{title} actual.gcode",
        )

    if not execution_already_linked:
        edge(execution_key, attempt_key, EdgeType.printed_as)
    edge(attempt_key, board_key, EdgeType.satisfies_plan)
