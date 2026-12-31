"""In-memory networkx graph: loaded from SQLite, kept in sync with writes."""

from __future__ import annotations

import logging
import sqlite3

import networkx as nx

from . import db
from .models import Edge, EdgeCreate, Node, NodeCreate, NodeUpdate, SubGraph

_log = logging.getLogger(__name__)

# Edge types that represent derivation (used for lineage traversal).
# Organizational edges (INCLUDES, REFERENCES, DOCUMENTED_BY) are excluded so
# Project nodes don't appear in lineage subgraphs.
_LINEAGE_EDGE_TYPES = {
    "SPAWNED",
    "DERIVED_FROM",
    "SLICED_TO",
    "EXPORTED_TO",
    "PART_OF",
    "PRINTED_AS",
    "USED_SPOOL",
}


class LineageGraph:
    """Wrapper around a networkx DiGraph, loaded from and synced to SQLite."""

    def __init__(self) -> None:
        self._g: nx.DiGraph = nx.DiGraph()

    # ------------------------------------------------------------------
    # Bulk load
    # ------------------------------------------------------------------

    def load(self, conn: sqlite3.Connection) -> None:
        self._g.clear()
        for node in db.list_nodes(conn, limit=100_000):
            self._add_node_to_graph(node)
        for edge in db.get_edges(conn):
            self._add_edge_to_graph(edge)

    # ------------------------------------------------------------------
    # Sync helpers (called after every write)
    # ------------------------------------------------------------------

    def _add_node_to_graph(self, node: Node) -> None:
        self._g.add_node(node.id, type=node.type.value, label=node.label)

    def _add_edge_to_graph(self, edge: Edge) -> None:
        self._g.add_edge(
            edge.from_id, edge.to_id, edge_type=edge.edge_type.value, id=edge.id
        )

    def remove_node(self, node_id: str) -> None:
        self._g.remove_node(node_id)

    def remove_edge_by_id(self, edge_id: str) -> None:
        for u, v, data in list(self._g.edges(data=True)):
            if data.get("id") == edge_id:
                self._g.remove_edge(u, v)
                return

    # ------------------------------------------------------------------
    # Write-through helpers (update DB then graph)
    # ------------------------------------------------------------------

    def add_node(self, conn: sqlite3.Connection, create: NodeCreate) -> Node:
        node = db.upsert_node(conn, create)
        self._add_node_to_graph(node)
        _log.info(
            "node created",
            extra={
                "node_id": node.id,
                "node_type": node.type.value,
                "label": node.label,
            },
        )
        return node

    def update_node(
        self, conn: sqlite3.Connection, node_id: str, upd: NodeUpdate
    ) -> Node:
        node = db.update_node(conn, node_id, upd)
        self._g.nodes[node_id].update(type=node.type.value, label=node.label)
        _log.info("node updated", extra={"node_id": node_id})
        return node

    def delete_node(self, conn: sqlite3.Connection, node_id: str) -> None:
        db.delete_node(conn, node_id)
        if node_id in self._g:
            self.remove_node(node_id)
        _log.info("node deleted", extra={"node_id": node_id})

    def add_edge(self, conn: sqlite3.Connection, create: EdgeCreate) -> Edge:
        edge = db.add_edge(conn, create)
        self._add_edge_to_graph(edge)
        _log.info(
            "edge created",
            extra={
                "edge_id": edge.id,
                "edge_type": edge.edge_type.value,
                "from_id": edge.from_id,
                "to_id": edge.to_id,
            },
        )
        return edge

    def delete_edge(self, conn: sqlite3.Connection, edge_id: str) -> None:
        db.delete_edge(conn, edge_id)
        self.remove_edge_by_id(edge_id)
        _log.info("edge deleted", extra={"edge_id": edge_id})

    # ------------------------------------------------------------------
    # Traversal
    # ------------------------------------------------------------------

    def get_lineage(
        self, conn: sqlite3.Connection, node_id: str, depth: int = 3
    ) -> SubGraph:
        """Return ancestor + descendant subgraph up to `depth` hops."""
        if node_id not in self._g:
            return SubGraph(nodes=[], edges=[])

        lineage_view = nx.subgraph_view(
            self._g,
            filter_edge=lambda u, v: (
                self._g[u][v].get("edge_type") in _LINEAGE_EDGE_TYPES
            ),
        )

        node_ids: set[str] = {node_id}

        # ancestors: walk reverse graph up to depth
        rev = lineage_view.reverse(copy=False)
        for nid in nx.single_source_shortest_path(rev, node_id, cutoff=depth):
            node_ids.add(nid)

        # descendants: walk forward up to depth
        for nid in nx.single_source_shortest_path(lineage_view, node_id, cutoff=depth):
            node_ids.add(nid)

        nodes = [db.get_node(conn, nid) for nid in node_ids if _node_exists(conn, nid)]
        edges = [
            db.get_edge(conn, data["id"])
            for u, v, data in self._g.edges(node_ids, data=True)
            if v in node_ids and "id" in data
        ]
        return SubGraph(nodes=nodes, edges=edges)

    def get_ancestors(
        self, conn: sqlite3.Connection, node_id: str, depth: int = 10
    ) -> list[Node]:
        if node_id not in self._g:
            return []
        rev = self._g.reverse(copy=False)
        ids = {
            nid
            for nid in nx.single_source_shortest_path(rev, node_id, cutoff=depth)
            if nid != node_id
        }
        return [db.get_node(conn, nid) for nid in ids if _node_exists(conn, nid)]

    def get_descendants(
        self, conn: sqlite3.Connection, node_id: str, depth: int = 10
    ) -> list[Node]:
        if node_id not in self._g:
            return []
        ids = {
            nid
            for nid in nx.single_source_shortest_path(self._g, node_id, cutoff=depth)
            if nid != node_id
        }
        return [db.get_node(conn, nid) for nid in ids if _node_exists(conn, nid)]


def _node_exists(conn: sqlite3.Connection, node_id: str) -> bool:
    row = conn.execute("SELECT 1 FROM nodes WHERE id = ?", (node_id,)).fetchone()
    return row is not None
