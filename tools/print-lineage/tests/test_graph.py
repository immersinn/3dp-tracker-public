"""Tests for graph.py: lineage traversal, depth limits."""

from lineage.graph import LineageGraph
from lineage.models import EdgeCreate, EdgeType, NodeCreate, NodeType, NodeUpdate


def _add(g, conn, t, label, path=None):
    return g.add_node(conn, NodeCreate(type=t, label=label, path=path))


def _link(g, conn, from_id, to_id, etype):
    return g.add_edge(conn, EdgeCreate(from_id=from_id, to_id=to_id, edge_type=etype))


def test_lineage_basic(graph, conn):
    src = _add(graph, conn, NodeType.source_link, "printables-url")
    cad = _add(graph, conn, NodeType.cad_file, "lid.FCStd")
    gcode = _add(graph, conn, NodeType.gcode_file, "lid.gcode")
    sliced = _add(graph, conn, NodeType.sliced_file, "lid.3mf")
    print_ = _add(graph, conn, NodeType.print_, "Print #1")

    _link(graph, conn, src.id, cad.id, EdgeType.spawned)
    _link(graph, conn, cad.id, sliced.id, EdgeType.sliced_to)
    _link(graph, conn, sliced.id, gcode.id, EdgeType.exported_to)
    _link(graph, conn, gcode.id, print_.id, EdgeType.printed_as)

    sg = graph.get_lineage(conn, sliced.id, depth=5)
    labels = {n.label for n in sg.nodes}
    assert "lid.FCStd" in labels
    assert "printables-url" in labels
    assert "Print #1" in labels


def test_lineage_depth_limit(graph, conn):
    cad = _add(graph, conn, NodeType.cad_file, "cad")
    gcode = _add(graph, conn, NodeType.gcode_file, "gcode")
    sliced = _add(graph, conn, NodeType.sliced_file, "sliced")
    print_ = _add(graph, conn, NodeType.print_, "print")

    _link(graph, conn, cad.id, sliced.id, EdgeType.sliced_to)
    _link(graph, conn, sliced.id, gcode.id, EdgeType.exported_to)
    _link(graph, conn, gcode.id, print_.id, EdgeType.printed_as)

    sg = graph.get_lineage(conn, gcode.id, depth=1)
    labels = {n.label for n in sg.nodes}
    assert "sliced" in labels
    assert "cad" not in labels  # 2 hops away
    assert "print" in labels


def test_get_ancestors(graph, conn):
    cad = _add(graph, conn, NodeType.cad_file, "cad")
    sliced = _add(graph, conn, NodeType.sliced_file, "sliced")
    _link(graph, conn, cad.id, sliced.id, EdgeType.sliced_to)
    ancestors = graph.get_ancestors(conn, sliced.id)
    assert any(n.label == "cad" for n in ancestors)


def test_get_descendants(graph, conn):
    cad = _add(graph, conn, NodeType.cad_file, "cad")
    sliced = _add(graph, conn, NodeType.sliced_file, "sliced")
    _link(graph, conn, cad.id, sliced.id, EdgeType.sliced_to)
    descendants = graph.get_descendants(conn, cad.id)
    assert any(n.label == "sliced" for n in descendants)


def test_multi_source_plate(graph, conn):
    """A SlicedFile can have SLICED_TO edges from multiple CADFiles."""
    cad1 = _add(graph, conn, NodeType.cad_file, "custom.FCStd")
    cad2 = _add(graph, conn, NodeType.cad_file, "3rd-party.stl")
    sliced = _add(graph, conn, NodeType.sliced_file, "mixed-plate.3mf")

    _link(graph, conn, cad1.id, sliced.id, EdgeType.sliced_to)
    _link(graph, conn, cad2.id, sliced.id, EdgeType.sliced_to)

    ancestors = graph.get_ancestors(conn, sliced.id)
    labels = {n.label for n in ancestors}
    assert "custom.FCStd" in labels
    assert "3rd-party.stl" in labels


def test_project_excluded_from_lineage(graph, conn):
    """INCLUDES/REFERENCES edges must not appear in lineage traversal."""
    project = _add(graph, conn, NodeType.project, "Hydro Tower")
    pp = _add(graph, conn, NodeType.printer_project, "Hydro Build")
    gcode = _add(graph, conn, NodeType.gcode_file, "base.gcode")

    _link(graph, conn, project.id, pp.id, EdgeType.includes)
    _link(graph, conn, pp.id, gcode.id, EdgeType.part_of)

    sg = graph.get_lineage(conn, gcode.id, depth=5)
    labels = {n.label for n in sg.nodes}
    assert "Hydro Tower" not in labels  # project excluded from lineage


def test_planning_edges_excluded_from_lineage(graph, conn):
    project = _add(graph, conn, NodeType.project, "Hydro Tower")
    part = _add(graph, conn, NodeType.build_part, "Lid")
    board = _add(graph, conn, NodeType.planned_board, "Lid board #1")
    sliced = _add(graph, conn, NodeType.sliced_file, "lid-a.3mf")
    gcode = _add(graph, conn, NodeType.gcode_file, "lid-a.gcode")
    print_ = _add(graph, conn, NodeType.print_, "Print #1")

    _link(graph, conn, part.id, project.id, EdgeType.realized_by)
    _link(graph, conn, part.id, board.id, EdgeType.requires_board)
    _link(graph, conn, board.id, gcode.id, EdgeType.targets)
    _link(graph, conn, sliced.id, gcode.id, EdgeType.exported_to)
    _link(graph, conn, gcode.id, print_.id, EdgeType.printed_as)
    _link(graph, conn, print_.id, board.id, EdgeType.satisfies_plan)

    sg = graph.get_lineage(conn, print_.id, depth=5)
    labels = {n.label for n in sg.nodes}
    assert "Lid" not in labels
    assert "Lid board #1" not in labels
    assert "lid-a.3mf" in labels
    assert "lid-a.gcode" in labels


def test_load_populates_graph_from_db(conn):
    """LineageGraph.load() picks up nodes and edges already in the DB."""
    g1 = LineageGraph()
    cad = g1.add_node(conn, NodeCreate(type=NodeType.cad_file, label="loaded.FCStd"))
    sliced = g1.add_node(
        conn, NodeCreate(type=NodeType.sliced_file, label="loaded.3mf")
    )
    g1.add_edge(
        conn, EdgeCreate(from_id=cad.id, to_id=sliced.id, edge_type=EdgeType.sliced_to)
    )

    g2 = LineageGraph()
    g2.load(conn)
    sg = g2.get_lineage(conn, sliced.id, depth=2)
    labels = {n.label for n in sg.nodes}
    assert "loaded.FCStd" in labels
    assert "loaded.3mf" in labels


def test_remove_edge_by_id(graph, conn):
    cad = _add(graph, conn, NodeType.cad_file, "cad")
    sliced = _add(graph, conn, NodeType.sliced_file, "sliced")
    edge = _link(graph, conn, cad.id, sliced.id, EdgeType.sliced_to)

    assert graph._g.has_edge(cad.id, sliced.id)
    graph.remove_edge_by_id(edge.id)
    assert not graph._g.has_edge(cad.id, sliced.id)


def test_remove_edge_by_id_nonexistent(graph, conn):
    """remove_edge_by_id with an unknown id is a no-op."""
    graph.remove_edge_by_id("nonexistent-edge-id")  # must not raise


def test_remove_edge_by_id_scans_past_non_matching_edges(graph, conn):
    """When multiple edges exist, remove_edge_by_id must keep scanning past
    edges whose id doesn't match before it finds and removes the right one."""
    cad = _add(graph, conn, NodeType.cad_file, "cad")
    sliced_a = _add(graph, conn, NodeType.sliced_file, "sliced-a")
    sliced_b = _add(graph, conn, NodeType.sliced_file, "sliced-b")
    edge_a = _link(graph, conn, cad.id, sliced_a.id, EdgeType.sliced_to)
    edge_b = _link(graph, conn, cad.id, sliced_b.id, EdgeType.sliced_to)

    graph.remove_edge_by_id(edge_b.id)

    assert graph._g.has_edge(cad.id, sliced_a.id)
    assert not graph._g.has_edge(cad.id, sliced_b.id)
    assert edge_a.id != edge_b.id


def test_delete_node_not_present_in_graph_is_skipped(graph, conn):
    """delete_node must tolerate a node id that exists in the DB but has
    fallen out of sync with the in-memory graph (e.g. loaded from a stale
    snapshot), skipping the graph removal instead of raising a KeyError."""
    cad = _add(graph, conn, NodeType.cad_file, "not-loaded")
    graph._g.remove_node(cad.id)  # simulate it being absent from the graph

    graph.delete_node(conn, cad.id)  # must not raise
    assert cad.id not in graph._g


def test_update_node_refreshes_graph_label(graph, conn):
    cad = _add(graph, conn, NodeType.cad_file, "old-label")
    graph.update_node(conn, cad.id, NodeUpdate(label="new-label"))
    assert graph._g.nodes[cad.id]["label"] == "new-label"


def test_delete_edge_removes_from_graph(graph, conn):
    cad = _add(graph, conn, NodeType.cad_file, "cad")
    sliced = _add(graph, conn, NodeType.sliced_file, "sliced")
    edge = _link(graph, conn, cad.id, sliced.id, EdgeType.sliced_to)

    graph.delete_edge(conn, edge.id)
    assert not graph._g.has_edge(cad.id, sliced.id)


def test_lineage_unknown_node_returns_empty(graph, conn):
    sg = graph.get_lineage(conn, "nonexistent-id", depth=3)
    assert sg.nodes == []
    assert sg.edges == []


def test_get_ancestors_unknown_node(graph, conn):
    assert graph.get_ancestors(conn, "nonexistent-id") == []


def test_get_descendants_unknown_node(graph, conn):
    assert graph.get_descendants(conn, "nonexistent-id") == []
