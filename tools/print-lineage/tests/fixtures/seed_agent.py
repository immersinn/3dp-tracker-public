"""Canonical seed dataset for agent tool tests (design.md D16)."""

from __future__ import annotations

import sqlite3

from lineage.db import add_edge, upsert_node
from lineage.models import EdgeCreate, EdgeType, NodeCreate, NodeType


def seed(conn: sqlite3.Connection) -> dict:
    """Insert D16 fixture data; return a dict of fixture-key → node id."""

    def node(type_: NodeType, label: str, meta: dict | None = None) -> str:
        n = upsert_node(conn, NodeCreate(type=type_, label=label, meta=meta or {}))
        return n.id

    def edge(from_id: str, to_id: str, edge_type: EdgeType) -> None:
        add_edge(conn, EdgeCreate(from_id=from_id, to_id=to_id, edge_type=edge_type))

    ids: dict[str, str] = {}

    # Projects
    ids["hydro_tower"] = node(NodeType.project, "Hydro Tower", {"status": "complete"})
    ids["rc_car"] = node(NodeType.project, "RC Car Body Kit", {"status": "complete"})
    ids["cable_org"] = node(
        NodeType.project, "Cable Organizer", {"status": "in_progress"}
    )
    ids["rpi_case"] = node(NodeType.project, "Raspberry Pi Case", {"status": "planned"})

    # FilamentSpools
    ids["egeloo_spool"] = node(
        NodeType.filament_spool,
        "Egeloo PLA Black #1",
        {"brand": "Egeloo", "material": "PLA", "color": "Black", "spool_index": 1},
    )
    ids["bambu_spool"] = node(
        NodeType.filament_spool,
        "Bambu PLA White #1",
        {"brand": "Bambu", "material": "PLA", "color": "White", "spool_index": 1},
    )

    # Prints
    ids["tower_base_print"] = node(
        NodeType.print_,
        "Tower base v1",
        {"date": "2026-06-01", "result": "success"},
    )
    ids["rc_body_print"] = node(
        NodeType.print_,
        "RC body v2",
        {"date": "2026-06-10", "result": "success"},
    )
    ids["cable_clip_print"] = node(
        NodeType.print_,
        "Cable clip",
        {"date": "2026-06-15", "result": "fail"},
    )

    # GCodeFile -> SlicedFile -> Print lineage chain
    ids["benchy_gcode"] = node(NodeType.gcode_file, "benchy.gcode")
    ids["benchy_sliced"] = node(NodeType.sliced_file, "benchy.3mf")
    ids["benchy_print"] = node(NodeType.print_, "Benchy calibration")
    edge(ids["benchy_gcode"], ids["benchy_sliced"], EdgeType.sliced_to)
    edge(ids["benchy_sliced"], ids["benchy_print"], EdgeType.printed_as)

    ids["tower_cad"] = node(NodeType.cad_file, "tower_base.FCStd")
    ids["tower_sliced"] = node(NodeType.sliced_file, "tower_base.3mf")
    ids["hydro_build"] = node(NodeType.printer_project, "Hydro Tower build")
    ids["tower_gcode"] = node(NodeType.gcode_file, "tower_base.gcode")

    edge(ids["tower_cad"], ids["tower_sliced"], EdgeType.sliced_to)
    edge(ids["tower_sliced"], ids["hydro_build"], EdgeType.part_of)
    edge(ids["hydro_tower"], ids["hydro_build"], EdgeType.includes)
    edge(ids["hydro_build"], ids["tower_gcode"], EdgeType.spawned)
    edge(ids["tower_gcode"], ids["tower_sliced"], EdgeType.sliced_to)
    edge(ids["tower_sliced"], ids["tower_base_print"], EdgeType.printed_as)
    edge(ids["tower_base_print"], ids["egeloo_spool"], EdgeType.used_spool)
    edge(ids["rc_body_print"], ids["bambu_spool"], EdgeType.used_spool)

    return ids
