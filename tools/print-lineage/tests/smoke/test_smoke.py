"""Smoke tests for update-filament-spool-tracking.

Run against a live stack:
    uv run pytest tests/smoke/ -v

The session fixture in conftest.py starts a real uvicorn server on a fresh
temp DB and tears it down after all tests complete.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import httpx
import pytest

from lineage.db import get_connection, init_db, list_nodes, upsert_node
from lineage.models import NodeCreate, NodeType

pytestmark = pytest.mark.smoke

_PROJECT_ROOT = Path(__file__).parent.parent.parent  # tools/print-lineage/


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _post(base_url: str, path: str, body: dict) -> dict:
    r = httpx.post(f"{base_url}{path}", json=body)
    r.raise_for_status()
    return r.json()


def _get(base_url: str, path: str) -> dict | list:
    r = httpx.get(f"{base_url}{path}")
    r.raise_for_status()
    return r.json()


def _patch(base_url: str, path: str, body: dict) -> dict:
    r = httpx.patch(f"{base_url}{path}", json=body)
    r.raise_for_status()
    return r.json()


def _spool(base_url: str, brand: str, material: str, color: str) -> dict:
    return _post(
        base_url,
        "/nodes",
        {
            "type": "FilamentSpool",
            "label": f"{brand} {material} {color}",
            "meta": {"brand": brand, "material": material, "color": color},
        },
    )


# ---------------------------------------------------------------------------
# 6.1 — FilamentSpool auto-index via API
# ---------------------------------------------------------------------------


def test_spool_first_of_triple_gets_index_1(live_server):
    base, _ = live_server
    spool = _spool(base, "SmokeA", "PLA", "White")
    assert spool["meta"]["spool_index"] == 1, spool["meta"]


def test_spool_second_same_triple_gets_index_2(live_server):
    base, _ = live_server
    s1 = _spool(base, "SmokeB", "PLA", "White")
    s2 = _spool(base, "SmokeB", "PLA", "White")
    assert s1["meta"]["spool_index"] == 1
    assert s2["meta"]["spool_index"] == 2


def test_spool_different_color_resets_index(live_server):
    base, _ = live_server
    _spool(base, "SmokeC", "PLA", "White")
    _spool(base, "SmokeC", "PLA", "White")
    gray = _spool(base, "SmokeC", "PLA", "Gray")
    assert gray["meta"]["spool_index"] == 1, "different color should start at 1"


# ---------------------------------------------------------------------------
# 6.2 — Multi-spool print with sequence props
# ---------------------------------------------------------------------------


def test_multi_spool_edges_carry_sequence(live_server):
    base, _ = live_server
    s1 = _spool(base, "SmokeD", "PLA", "Black")
    s2 = _spool(base, "SmokeD", "PLA", "Black")
    print_node = _post(
        base, "/nodes", {"type": "Print", "label": "Smoke print", "meta": {}}
    )

    e1 = _post(
        base,
        "/edges",
        {
            "from_id": print_node["id"],
            "to_id": s1["id"],
            "edge_type": "USED_SPOOL",
            "props": {"sequence": 1},
        },
    )
    e2 = _post(
        base,
        "/edges",
        {
            "from_id": print_node["id"],
            "to_id": s2["id"],
            "edge_type": "USED_SPOOL",
            "props": {"sequence": 2},
        },
    )

    assert e1["props"]["sequence"] == 1
    assert e2["props"]["sequence"] == 2

    edges = _get(base, f"/edges?from_id={print_node['id']}")
    sequences = sorted(e["props"]["sequence"] for e in edges)
    assert sequences == [1, 2]


# ---------------------------------------------------------------------------
# 6.3 — Lineage query includes both spools
# ---------------------------------------------------------------------------


def test_print_lineage_includes_both_spools(live_server):
    base, _ = live_server
    s1 = _spool(base, "SmokeE", "PETG", "Red")
    s2 = _spool(base, "SmokeE", "PETG", "Red")
    print_node = _post(
        base, "/nodes", {"type": "Print", "label": "Lineage smoke", "meta": {}}
    )
    _post(
        base,
        "/edges",
        {
            "from_id": print_node["id"],
            "to_id": s1["id"],
            "edge_type": "USED_SPOOL",
            "props": {"sequence": 1},
        },
    )
    _post(
        base,
        "/edges",
        {
            "from_id": print_node["id"],
            "to_id": s2["id"],
            "edge_type": "USED_SPOOL",
            "props": {"sequence": 2},
        },
    )

    lineage = _get(base, f"/nodes/{print_node['id']}/lineage?depth=2")
    node_ids = {n["id"] for n in lineage["nodes"]}
    assert s1["id"] in node_ids, "first spool missing from lineage"
    assert s2["id"] in node_ids, "second spool missing from lineage"


# ---------------------------------------------------------------------------
# Tag catalog and Project tag updates
# ---------------------------------------------------------------------------


def test_tag_catalog_tracks_live_project_updates(live_server):
    base, _ = live_server
    prefix = "smoke-tags-"
    shared = f"{prefix}shared"
    project_old = f"{prefix}project-old"
    project_new = f"{prefix}project-new"
    cad_only = f"{prefix}cad-only"

    project = _post(
        base,
        "/nodes",
        {
            "type": "Project",
            "label": "Smoke tag project",
            "tags": [shared, project_old],
        },
    )
    _post(
        base,
        "/nodes",
        {
            "type": "CADFile",
            "label": "smoke-tags.FCStd",
            "tags": [shared, cad_only],
        },
    )

    catalog = _get(base, "/meta/tags")
    assert sorted(tag for tag in catalog if tag.startswith(prefix)) == [
        cad_only,
        project_old,
        shared,
    ]

    updated = _patch(
        base,
        f"/nodes/{project['id']}",
        {"tags": [shared, project_new]},
    )
    assert updated["tags"] == [shared, project_new]

    reloaded = _get(base, f"/projects/{project['id']}")
    assert reloaded["tags"] == [shared, project_new]

    updated_catalog = _get(base, "/meta/tags")
    assert sorted(tag for tag in updated_catalog if tag.startswith(prefix)) == [
        cad_only,
        project_new,
        shared,
    ]
    assert project_old not in updated_catalog


# ---------------------------------------------------------------------------
# 6.4 — CLI backfill-spool-index (isolated DB, no live server needed)
# ---------------------------------------------------------------------------


def test_cli_backfill_dry_run_shows_proposals(tmp_path):
    db_path = str(tmp_path / "backfill.db")
    conn = get_connection(db_path)
    init_db(conn)
    meta = {"brand": "Hatchbox", "material": "PLA", "color": "Silver"}
    upsert_node(
        conn,
        NodeCreate(
            type=NodeType.filament_spool, label="Hatchbox PLA Silver", meta=meta
        ),
    )
    upsert_node(
        conn,
        NodeCreate(
            type=NodeType.filament_spool, label="Hatchbox PLA Silver", meta=meta
        ),
    )
    conn.close()

    result = subprocess.run(
        ["uv", "run", "lineage", "backfill-spool-index", "--db", db_path],
        cwd=str(_PROJECT_ROOT),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "Dry-run" in result.stdout
    assert "2 node(s) would be updated" in result.stdout

    # Confirm no changes applied
    conn = get_connection(db_path)
    spools = list_nodes(conn, node_type=NodeType.filament_spool, limit=100)
    conn.close()
    assert all(s.meta.get("spool_index") is None for s in spools)


def test_cli_backfill_apply_assigns_and_is_idempotent(tmp_path):
    db_path = str(tmp_path / "backfill.db")
    conn = get_connection(db_path)
    init_db(conn)
    meta = {"brand": "Polymaker", "material": "PETG", "color": "Blue"}
    upsert_node(
        conn,
        NodeCreate(
            type=NodeType.filament_spool, label="Polymaker PETG Blue", meta=meta
        ),
    )
    upsert_node(
        conn,
        NodeCreate(
            type=NodeType.filament_spool, label="Polymaker PETG Blue", meta=meta
        ),
    )
    conn.close()

    result = subprocess.run(
        ["uv", "run", "lineage", "backfill-spool-index", "--db", db_path, "--yes"],
        cwd=str(_PROJECT_ROOT),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "Done: 2 node(s) updated" in result.stdout

    conn = get_connection(db_path)
    spools = list_nodes(conn, node_type=NodeType.filament_spool, limit=100)
    conn.close()
    assert sorted(s.meta["spool_index"] for s in spools) == [1, 2]

    # Second run — idempotent
    result2 = subprocess.run(
        ["uv", "run", "lineage", "backfill-spool-index", "--db", db_path, "--yes"],
        cwd=str(_PROJECT_ROOT),
        capture_output=True,
        text=True,
    )
    assert result2.returncode == 0
    assert "No unindexed" in result2.stdout
