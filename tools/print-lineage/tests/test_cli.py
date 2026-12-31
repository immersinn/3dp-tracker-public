"""Tests for the lineage CLI — backfill-spool-index command."""

from __future__ import annotations

import time

import pytest

from lineage.cli import _backfill_spool_index
from lineage.db import get_connection, get_node, init_db, upsert_node
from lineage.models import NodeCreate, NodeType


@pytest.fixture
def db(tmp_path):
    path = str(tmp_path / "test.db")
    conn = get_connection(path)
    init_db(conn)
    conn.close()
    return path


def _make_spool(
    db_path: str, brand: str, material: str, color: str, label: str | None = None
) -> str:
    conn = get_connection(db_path)
    meta = {"brand": brand, "material": material, "color": color}
    node = upsert_node(
        conn,
        NodeCreate(
            type=NodeType.filament_spool,
            label=label or f"{brand} {material} {color}",
            meta=meta,
        ),
    )
    conn.close()
    return node.id


def test_backfill_dry_run_no_changes(db, capsys):
    nid1 = _make_spool(db, "Bambu", "PLA", "White")
    nid2 = _make_spool(db, "Bambu", "PLA", "White")

    _backfill_spool_index(db, apply=False)

    out = capsys.readouterr().out
    assert "Dry-run" in out
    # Nodes should remain unindexed
    conn = get_connection(db)
    assert get_node(conn, nid1).meta.get("spool_index") is None
    assert get_node(conn, nid2).meta.get("spool_index") is None
    conn.close()


def test_backfill_apply_assigns_indices_sorted_by_created_at(db, capsys):
    # Create with slight delay so created_at differs
    nid1 = _make_spool(db, "Bambu", "PLA", "White", label="Spool 1")
    time.sleep(0.01)
    nid2 = _make_spool(db, "Bambu", "PLA", "White", label="Spool 2")

    _backfill_spool_index(db, apply=True)

    conn = get_connection(db)
    assert get_node(conn, nid1).meta["spool_index"] == 1
    assert get_node(conn, nid2).meta["spool_index"] == 2
    conn.close()


def test_backfill_apply_is_idempotent(db, capsys):
    nid = _make_spool(db, "Bambu", "PLA", "White")

    _backfill_spool_index(db, apply=True)
    capsys.readouterr()  # clear output

    _backfill_spool_index(db, apply=True)  # second run
    out = capsys.readouterr().out
    assert "No unindexed FilamentSpool nodes found" in out

    conn = get_connection(db)
    assert get_node(conn, nid).meta["spool_index"] == 1
    conn.close()


def test_backfill_separate_triples_indexed_independently(db, capsys):
    nid_white = _make_spool(db, "Bambu", "PLA", "White")
    nid_gray = _make_spool(db, "Bambu", "PLA", "Gray")

    _backfill_spool_index(db, apply=True)

    conn = get_connection(db)
    assert get_node(conn, nid_white).meta["spool_index"] == 1
    assert get_node(conn, nid_gray).meta["spool_index"] == 1
    conn.close()


def test_backfill_skips_already_indexed_nodes(db, capsys):
    # This node is pre-indexed (as if created after the feature shipped)
    conn = get_connection(db)
    node = upsert_node(
        conn,
        NodeCreate(
            type=NodeType.filament_spool,
            label="Pre-indexed",
            meta={
                "brand": "Bambu",
                "material": "PLA",
                "color": "White",
                "spool_index": 1,
            },
        ),
    )
    conn.close()

    # A second unindexed spool with same triple should get index 2
    nid2 = _make_spool(db, "Bambu", "PLA", "White", label="Unindexed")
    _backfill_spool_index(db, apply=True)

    conn = get_connection(db)
    assert get_node(conn, node.id).meta["spool_index"] == 1  # unchanged
    assert get_node(conn, nid2).meta["spool_index"] == 2
    conn.close()


def test_backfill_empty_db(db, capsys):
    _backfill_spool_index(db, apply=False)
    out = capsys.readouterr().out
    assert "No unindexed" in out
