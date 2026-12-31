"""Tests for db.py: node/edge CRUD and FTS search."""

import sqlite3

import pytest

from lineage.db import (
    PlannedBoardSourceSelectionError,
    add_edge,
    create_build_part_with_owner,
    create_planned_board_with_edges,
    delete_build_part_with_boards,
    delete_edge,
    delete_node,
    delete_project_with_build_plan,
    get_edge,
    get_edges,
    get_node,
    list_nodes,
    list_tags,
    search_nodes,
    swap_planned_board_sequences,
    update_node,
    upsert_node,
)
from lineage.models import EdgeCreate, EdgeType, NodeCreate, NodeType, NodeUpdate


def _make_cad(label="lid.FCStd", path="/tmp/lid.FCStd"):
    return NodeCreate(type=NodeType.cad_file, label=label, path=path, tags=["hydro"])


def test_upsert_node_creates(conn):
    node = upsert_node(conn, _make_cad())
    assert node.id
    assert node.label == "lid.FCStd"
    assert "hydro" in node.tags


def test_upsert_node_deduplicates_by_path(conn):
    n1 = upsert_node(conn, _make_cad())
    n2 = upsert_node(
        conn,
        NodeCreate(
            type=NodeType.cad_file, label="lid-updated.FCStd", path="/tmp/lid.FCStd"
        ),
    )
    assert n1.id == n2.id
    assert get_node(conn, n1.id).label == "lid-updated.FCStd"


def test_get_node_not_found(conn):
    with pytest.raises(KeyError):
        get_node(conn, "nonexistent")


def test_list_nodes_by_type(conn):
    upsert_node(conn, _make_cad())
    upsert_node(conn, NodeCreate(type=NodeType.gcode_file, label="lid.gcode"))
    cads = list_nodes(conn, node_type=NodeType.cad_file)
    assert all(n.type == NodeType.cad_file for n in cads)
    assert len(cads) == 1


def test_list_tags_sorted_deduplicated_and_ignores_empty_values(conn):
    upsert_node(
        conn,
        NodeCreate(
            type=NodeType.project,
            label="Project",
            tags=["tpu", "fdm", "fdm", ""],
        ),
    )
    upsert_node(
        conn,
        NodeCreate(
            type=NodeType.cad_file,
            label="part.FCStd",
            tags=["petg", "FDM", "fdm"],
        ),
    )

    assert list_tags(conn) == ["FDM", "fdm", "petg", "tpu"]


def test_list_tags_empty_catalog(conn):
    upsert_node(conn, NodeCreate(type=NodeType.project, label="Untagged"))
    upsert_node(
        conn,
        NodeCreate(type=NodeType.cad_file, label="Empty tags", tags=["", "   "]),
    )

    assert list_tags(conn) == []


def test_update_node(conn):
    node = upsert_node(conn, _make_cad())
    updated = update_node(conn, node.id, NodeUpdate(label="new-label"))
    assert updated.label == "new-label"


def test_delete_node(conn):
    node = upsert_node(conn, _make_cad())
    delete_node(conn, node.id)
    with pytest.raises(KeyError):
        get_node(conn, node.id)


def test_edge_crud(conn):
    n1 = upsert_node(conn, _make_cad("cad1.FCStd", "/tmp/cad1.FCStd"))
    n2 = upsert_node(conn, NodeCreate(type=NodeType.sliced_file, label="plate.3mf"))
    edge = add_edge(
        conn, EdgeCreate(from_id=n1.id, to_id=n2.id, edge_type=EdgeType.sliced_to)
    )
    assert edge.edge_type == EdgeType.sliced_to

    edges = get_edges(conn, from_id=n1.id)
    assert len(edges) == 1

    delete_edge(conn, edge.id)
    assert get_edges(conn, from_id=n1.id) == []


def test_fts_search(conn):
    upsert_node(
        conn,
        NodeCreate(type=NodeType.cad_file, label="benchy-v2", tags=["calibration"]),
    )
    upsert_node(
        conn, NodeCreate(type=NodeType.cad_file, label="hydro-base", tags=["tower"])
    )
    results = search_nodes(conn, "benchy")
    assert len(results) == 1
    assert results[0].label == "benchy-v2"


def test_fts_search_by_tag(conn):
    upsert_node(
        conn, NodeCreate(type=NodeType.cad_file, label="module-v1", tags=["tower"])
    )
    results = search_nodes(conn, "tower")
    assert len(results) == 1


def test_get_edge_not_found(conn):
    with pytest.raises(KeyError):
        get_edge(conn, "nonexistent-edge-id")


def test_get_edges_by_to_id(conn):
    n1 = upsert_node(conn, _make_cad("a.FCStd", "/tmp/a.FCStd"))
    n2 = upsert_node(conn, NodeCreate(type=NodeType.sliced_file, label="a.3mf"))
    add_edge(conn, EdgeCreate(from_id=n1.id, to_id=n2.id, edge_type=EdgeType.sliced_to))

    edges = get_edges(conn, to_id=n2.id)
    assert len(edges) == 1
    assert edges[0].to_id == n2.id


def test_get_edges_by_edge_type(conn):
    n1 = upsert_node(conn, _make_cad("b.FCStd", "/tmp/b.FCStd"))
    n2 = upsert_node(conn, NodeCreate(type=NodeType.sliced_file, label="b.3mf"))
    add_edge(conn, EdgeCreate(from_id=n1.id, to_id=n2.id, edge_type=EdgeType.sliced_to))
    add_edge(
        conn, EdgeCreate(from_id=n1.id, to_id=n2.id, edge_type=EdgeType.exported_to)
    )

    edges = get_edges(conn, edge_type=EdgeType.sliced_to)
    assert len(edges) == 1
    assert edges[0].edge_type == EdgeType.sliced_to


# ---------------------------------------------------------------------------
# create_build_part_with_owner / create_planned_board_with_edges
# ---------------------------------------------------------------------------


def test_create_build_part_with_owner_success(conn):
    project = upsert_node(conn, NodeCreate(type=NodeType.project, label="Hydro Tower"))
    part, edge = create_build_part_with_owner(
        conn, NodeCreate(type=NodeType.build_part, label="Lid"), project.id
    )
    assert part.type == NodeType.build_part
    assert edge.edge_type == EdgeType.realized_by
    assert edge.from_id == part.id
    assert edge.to_id == project.id
    assert get_node(conn, part.id) == part
    assert get_edge(conn, edge.id) == edge


def test_create_build_part_with_owner_rolls_back_on_missing_project(conn):
    """If the REALIZED_BY edge's `to_id` doesn't reference a real node, the
    foreign-key constraint fails the edge insert; the BuildPart node insert
    earlier in the same transaction must roll back too, not persist as an
    orphan."""
    part_create = NodeCreate(type=NodeType.build_part, label="Lid")
    with pytest.raises(sqlite3.IntegrityError):
        create_build_part_with_owner(conn, part_create, "missing-project-id")

    assert list_nodes(conn, node_type=NodeType.build_part) == []


def test_create_planned_board_with_edges_success(conn):
    project = upsert_node(conn, NodeCreate(type=NodeType.project, label="Hydro Tower"))
    part = upsert_node(conn, NodeCreate(type=NodeType.build_part, label="Lid"))
    add_edge(
        conn,
        EdgeCreate(from_id=part.id, to_id=project.id, edge_type=EdgeType.realized_by),
    )
    sliced = upsert_node(conn, NodeCreate(type=NodeType.sliced_file, label="lid-a.3mf"))
    gcode = upsert_node(conn, NodeCreate(type=NodeType.gcode_file, label="lid-a.gcode"))
    add_edge(
        conn,
        EdgeCreate(
            from_id=part.id,
            to_id=sliced.id,
            edge_type=EdgeType.references,
        ),
    )

    board, requires_edge, targets_edge, exported_to_edge = (
        create_planned_board_with_edges(
            conn,
            NodeCreate(type=NodeType.planned_board, label="lid-a.gcode"),
            part.id,
            1,
            gcode.id,
            sliced.id,
        )
    )
    assert board.type == NodeType.planned_board
    assert requires_edge.edge_type == EdgeType.requires_board
    assert requires_edge.from_id == part.id
    assert requires_edge.to_id == board.id
    assert requires_edge.props["sequence"] == 1
    assert targets_edge.edge_type == EdgeType.targets
    assert targets_edge.from_id == board.id
    assert targets_edge.to_id == gcode.id
    assert exported_to_edge.edge_type == EdgeType.exported_to
    assert exported_to_edge.from_id == sliced.id
    assert exported_to_edge.to_id == gcode.id


def test_create_planned_board_with_edges_rejects_missing_source(conn):
    """A nonexistent selected SlicedFile cannot create a board."""
    part = upsert_node(conn, NodeCreate(type=NodeType.build_part, label="Lid"))
    gcode = upsert_node(conn, NodeCreate(type=NodeType.gcode_file, label="lid.gcode"))
    board_create = NodeCreate(type=NodeType.planned_board, label="lid-a.gcode")

    with pytest.raises(PlannedBoardSourceSelectionError):
        create_planned_board_with_edges(
            conn, board_create, part.id, 1, gcode.id, "missing-sliced-id"
        )

    assert list_nodes(conn, node_type=NodeType.planned_board) == []
    assert get_edges(conn, from_id=part.id, edge_type=EdgeType.requires_board) == []


def test_create_planned_board_rechecks_selected_master_inside_transaction(conn):
    """A selected master that is no longer referenced cannot create a board."""
    part = upsert_node(conn, NodeCreate(type=NodeType.build_part, label="Lid"))
    referenced = upsert_node(
        conn, NodeCreate(type=NodeType.sliced_file, label="lid.3mf")
    )
    unreferenced = upsert_node(
        conn, NodeCreate(type=NodeType.sliced_file, label="other.3mf")
    )
    gcode = upsert_node(conn, NodeCreate(type=NodeType.gcode_file, label="lid.gcode"))
    add_edge(
        conn,
        EdgeCreate(
            from_id=part.id,
            to_id=referenced.id,
            edge_type=EdgeType.references,
        ),
    )

    with pytest.raises(
        PlannedBoardSourceSelectionError,
        match="source_sliced_file_id must identify a SlicedFile master",
    ):
        create_planned_board_with_edges(
            conn,
            NodeCreate(type=NodeType.planned_board, label="Lid board"),
            part.id,
            1,
            gcode.id,
            unreferenced.id,
        )

    assert list_nodes(conn, node_type=NodeType.planned_board) == []
    assert get_edges(conn, from_id=part.id, edge_type=EdgeType.requires_board) == []
    assert get_edges(conn, to_id=gcode.id, edge_type=EdgeType.targets) == []
    assert get_edges(conn, to_id=gcode.id, edge_type=EdgeType.exported_to) == []


@pytest.mark.parametrize("bad_sequence", [0, -1, "first", True])
def test_create_planned_board_with_edges_rejects_invalid_sequence(conn, bad_sequence):
    part = upsert_node(conn, NodeCreate(type=NodeType.build_part, label="Lid"))
    sliced = upsert_node(conn, NodeCreate(type=NodeType.sliced_file, label="lid-a.3mf"))
    gcode = upsert_node(conn, NodeCreate(type=NodeType.gcode_file, label="lid-a.gcode"))
    board_create = NodeCreate(type=NodeType.planned_board, label="lid-a.gcode")

    with pytest.raises(ValueError):
        create_planned_board_with_edges(
            conn, board_create, part.id, bad_sequence, gcode.id, sliced.id
        )

    assert list_nodes(conn, node_type=NodeType.planned_board) == []


def test_delete_build_part_with_boards_rolls_back_on_failure(conn):
    part = upsert_node(conn, NodeCreate(type=NodeType.build_part, label="Lid"))
    board = upsert_node(
        conn, NodeCreate(type=NodeType.planned_board, label="lid-a.gcode")
    )
    add_edge(
        conn,
        EdgeCreate(
            from_id=part.id,
            to_id=board.id,
            edge_type=EdgeType.requires_board,
            props={"sequence": 1},
        ),
    )
    conn.execute(
        """CREATE TRIGGER abort_part_delete BEFORE DELETE ON nodes
            WHEN OLD.type = 'BuildPart'
            BEGIN SELECT RAISE(ABORT, 'injected delete failure'); END"""
    )
    conn.commit()

    with pytest.raises(sqlite3.IntegrityError):
        delete_build_part_with_boards(conn, part.id)

    assert get_node(conn, part.id) == part
    assert get_node(conn, board.id) == board


def test_delete_project_with_build_plan_rolls_back_on_failure(conn):
    project = upsert_node(conn, NodeCreate(type=NodeType.project, label="Tower"))
    part = upsert_node(conn, NodeCreate(type=NodeType.build_part, label="Lid"))
    board = upsert_node(
        conn, NodeCreate(type=NodeType.planned_board, label="lid-a.gcode")
    )
    add_edge(
        conn,
        EdgeCreate(
            from_id=part.id,
            to_id=project.id,
            edge_type=EdgeType.realized_by,
        ),
    )
    add_edge(
        conn,
        EdgeCreate(
            from_id=part.id,
            to_id=board.id,
            edge_type=EdgeType.requires_board,
            props={"sequence": 1},
        ),
    )
    conn.execute(
        """CREATE TRIGGER abort_project_delete BEFORE DELETE ON nodes
            WHEN OLD.type = 'Project'
            BEGIN SELECT RAISE(ABORT, 'injected delete failure'); END"""
    )
    conn.commit()

    with pytest.raises(sqlite3.IntegrityError):
        delete_project_with_build_plan(conn, project.id)

    assert get_node(conn, project.id) == project
    assert get_node(conn, part.id) == part
    assert get_node(conn, board.id) == board


def test_swap_planned_board_sequences_rejects_corrupt_hierarchy_without_writes(conn):
    part = upsert_node(conn, NodeCreate(type=NodeType.build_part, label="Lid"))
    boards = [
        upsert_node(
            conn,
            NodeCreate(type=NodeType.planned_board, label=f"lid-{index}.gcode"),
        )
        for index in range(3)
    ]
    edges = [
        add_edge(
            conn,
            EdgeCreate(
                from_id=part.id,
                to_id=board.id,
                edge_type=EdgeType.requires_board,
                props={"sequence": sequence},
            ),
        )
        for board, sequence in zip(boards, (1, 2, 2), strict=True)
    ]

    with pytest.raises(ValueError, match="must be unique"):
        swap_planned_board_sequences(conn, part.id, boards[0].id, boards[1].id)

    assert [get_edge(conn, edge.id).props["sequence"] for edge in edges] == [1, 2, 2]
