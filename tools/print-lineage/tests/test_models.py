"""Focused unit tests for lineage.models — default-factory behaviour that
isn't otherwise exercised by the db/api layers (which always pass an
explicit id generated via uuid.uuid4() before constructing a Node)."""

import uuid

from lineage.models import Edge, EdgeType, Node, NodeType


def test_node_default_id_is_generated_when_omitted():
    """Node.id falls back to `_new_id()` (a fresh uuid4 string) when no id
    is supplied to the constructor directly."""
    node = Node(type=NodeType.cad_file, label="untitled.FCStd")
    assert isinstance(node.id, str)
    # Must round-trip as a valid UUID and not collide across instances.
    uuid.UUID(node.id)
    other = Node(type=NodeType.cad_file, label="untitled.FCStd")
    assert node.id != other.id


def test_edge_default_id_is_generated_when_omitted():
    """Edge.id shares the same default factory as Node.id."""
    edge = Edge(from_id="a", to_id="b", edge_type=EdgeType.sliced_to)
    uuid.UUID(edge.id)
