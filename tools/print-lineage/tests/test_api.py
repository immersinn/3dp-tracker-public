"""Integration tests for the FastAPI endpoints."""

import asyncio
import threading
import uuid
from unittest.mock import MagicMock, call

import pytest
from fastapi.testclient import TestClient

from lineage.api import app
from lineage.db import get_connection, get_edges, init_db, list_nodes
from lineage.models import PrintExecutionUpdate, ProjectStatus


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    monkeypatch.setenv("LINEAGE_DB", db_path)

    # Reset module-level state
    import lineage.api as api_mod

    api_mod.DB_PATH = db_path
    api_mod._conn = get_connection(db_path)
    init_db(api_mod._conn)
    api_mod._graph = type(api_mod._graph)()
    api_mod._graph.load(api_mod._conn)

    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


def test_create_and_get_node(client):
    resp = client.post(
        "/nodes", json={"type": "CADFile", "label": "lid.FCStd", "tags": ["hydro"]}
    )
    assert resp.status_code == 201
    node_id = resp.json()["id"]

    resp2 = client.get(f"/nodes/{node_id}")
    assert resp2.status_code == 200
    assert resp2.json()["label"] == "lid.FCStd"


def test_list_nodes_by_type(client):
    client.post("/nodes", json={"type": "CADFile", "label": "a.FCStd"})
    client.post("/nodes", json={"type": "GCodeFile", "label": "a.gcode"})
    resp = client.get("/nodes?type=CADFile")
    assert all(n["type"] == "CADFile" for n in resp.json())


def test_create_edge_and_lineage(client):
    n1 = client.post("/nodes", json={"type": "CADFile", "label": "cad"}).json()
    n2 = client.post("/nodes", json={"type": "SlicedFile", "label": "sliced"}).json()
    client.post(
        "/edges",
        json={"from_id": n1["id"], "to_id": n2["id"], "edge_type": "SLICED_TO"},
    )

    resp = client.get(f"/nodes/{n2['id']}/lineage?depth=2")
    assert resp.status_code == 200
    labels = {n["label"] for n in resp.json()["nodes"]}
    assert "cad" in labels


def test_execution_edges_enforce_canonical_types_and_cardinality(client):
    cad = client.post("/nodes", json={"type": "CADFile", "label": "part.FCStd"}).json()
    gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "part.gcode"}
    ).json()
    other_gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "other.gcode"}
    ).json()
    sliced = client.post(
        "/nodes", json={"type": "SlicedFile", "label": "part.3mf"}
    ).json()
    other_sliced = client.post(
        "/nodes", json={"type": "SlicedFile", "label": "other.3mf"}
    ).json()
    board = client.post(
        "/nodes", json={"type": "PlannedBoard", "label": "Planned board"}
    ).json()
    print_ = client.post("/nodes", json={"type": "Print", "label": "Attempt"}).json()
    other_print = client.post(
        "/nodes", json={"type": "Print", "label": "Other attempt"}
    ).json()

    assert (
        client.post(
            "/edges",
            json={
                "from_id": cad["id"],
                "to_id": sliced["id"],
                "edge_type": "SLICED_TO",
            },
        ).status_code
        == 201
    )
    legacy_slicing = client.post(
        "/edges",
        json={
            "from_id": gcode["id"],
            "to_id": sliced["id"],
            "edge_type": "SLICED_TO",
        },
    )
    assert legacy_slicing.status_code == 422
    assert "Expected CADFile node" in legacy_slicing.json()["detail"]

    assert (
        client.post(
            "/edges",
            json={
                "from_id": sliced["id"],
                "to_id": gcode["id"],
                "edge_type": "EXPORTED_TO",
            },
        ).status_code
        == 201
    )
    conflicting_export = client.post(
        "/edges",
        json={
            "from_id": other_sliced["id"],
            "to_id": gcode["id"],
            "edge_type": "EXPORTED_TO",
        },
    )
    assert conflicting_export.status_code == 409
    assert "different SlicedFile source" in conflicting_export.json()["detail"]

    wrong_slicing_direction = client.post(
        "/edges",
        json={
            "from_id": sliced["id"],
            "to_id": gcode["id"],
            "edge_type": "SLICED_TO",
        },
    )
    assert wrong_slicing_direction.status_code == 422
    assert "Expected CADFile node" in wrong_slicing_direction.json()["detail"]

    assert (
        client.post(
            "/edges",
            json={
                "from_id": gcode["id"],
                "to_id": print_["id"],
                "edge_type": "PRINTED_AS",
            },
        ).status_code
        == 201
    )
    wrong_execution_source = client.post(
        "/edges",
        json={
            "from_id": sliced["id"],
            "to_id": print_["id"],
            "edge_type": "PRINTED_AS",
        },
    )
    assert wrong_execution_source.status_code == 422
    assert "Expected GCodeFile node" in wrong_execution_source.json()["detail"]

    wrong_execution_target = client.post(
        "/edges",
        json={
            "from_id": gcode["id"],
            "to_id": gcode["id"],
            "edge_type": "PRINTED_AS",
        },
    )
    assert wrong_execution_target.status_code == 422
    assert "Expected Print node" in wrong_execution_target.json()["detail"]

    wrong_board_target = client.post(
        "/edges",
        json={
            "from_id": board["id"],
            "to_id": sliced["id"],
            "edge_type": "TARGETS",
        },
    )
    assert wrong_board_target.status_code == 422
    assert "Expected GCodeFile node" in wrong_board_target.json()["detail"]
    assert (
        client.post(
            "/edges",
            json={
                "from_id": board["id"],
                "to_id": gcode["id"],
                "edge_type": "TARGETS",
            },
        ).status_code
        == 201
    )
    duplicate_board_target = client.post(
        "/edges",
        json={
            "from_id": board["id"],
            "to_id": other_gcode["id"],
            "edge_type": "TARGETS",
        },
    )
    assert duplicate_board_target.status_code == 409
    assert "already has a target" in duplicate_board_target.json()["detail"]

    second_execution = client.post(
        "/edges",
        json={
            "from_id": other_gcode["id"],
            "to_id": print_["id"],
            "edge_type": "PRINTED_AS",
        },
    )
    assert second_execution.status_code == 409
    assert "already has an execution GCodeFile" in second_execution.json()["detail"]
    assert (
        client.post(
            "/edges",
            json={
                "from_id": gcode["id"],
                "to_id": other_print["id"],
                "edge_type": "PRINTED_AS",
            },
        ).status_code
        == 201
    )


def test_create_edge_404s_for_missing_source_or_target(client):
    node = client.post("/nodes", json={"type": "CADFile", "label": "cad"}).json()

    missing_source = client.post(
        "/edges",
        json={
            "from_id": "missing-source",
            "to_id": node["id"],
            "edge_type": "DERIVED_FROM",
        },
    )
    assert missing_source.status_code == 404
    assert "Source node not found" in missing_source.json()["detail"]

    missing_target = client.post(
        "/edges",
        json={
            "from_id": node["id"],
            "to_id": "missing-target",
            "edge_type": "DERIVED_FROM",
        },
    )
    assert missing_target.status_code == 404
    assert "Target node not found" in missing_target.json()["detail"]
    assert client.get("/edges").json() == []


def test_search(client):
    client.post(
        "/nodes",
        json={"type": "CADFile", "label": "benchy-test", "tags": ["calibration"]},
    )
    resp = client.get("/search?q=benchy")
    assert resp.status_code == 200
    assert any(n["label"] == "benchy-test" for n in resp.json())


def test_scan_endpoint(client, tmp_path):
    (tmp_path / "part.FCStd").touch()
    resp = client.post("/scan", json={"root": str(tmp_path)})
    assert resp.status_code == 200
    assert any(s["detected_type"] == "CADFile" for s in resp.json())


def test_projects_endpoint(client):
    client.post("/nodes", json={"type": "Project", "label": "Hydro Tower"})
    resp = client.get("/projects")
    assert resp.status_code == 200
    assert any(p["label"] == "Hydro Tower" for p in resp.json())


def test_delete_node(client):
    n = client.post("/nodes", json={"type": "CADFile", "label": "to-delete"}).json()
    resp = client.delete(f"/nodes/{n['id']}")
    assert resp.status_code == 204
    assert client.get(f"/nodes/{n['id']}").status_code == 404


def test_scan_invalid_dir(client):
    resp = client.post("/scan", json={"root": "/nonexistent/path"})
    assert resp.status_code == 400


def test_update_node(client):
    n = client.post("/nodes", json={"type": "CADFile", "label": "original"}).json()
    resp = client.patch(f"/nodes/{n['id']}", json={"label": "updated"})
    assert resp.status_code == 200
    assert resp.json()["label"] == "updated"


def test_update_node_not_found(client):
    resp = client.patch("/nodes/nonexistent-id", json={"label": "x"})
    assert resp.status_code == 404


def test_update_node_with_meta_validates_against_type_schema(client):
    """PATCH-ing `meta` re-validates it against the node's own type schema
    (not just any schema), so an unknown field is silently dropped rather
    than rejected."""
    n = client.post(
        "/nodes", json={"type": "CADFile", "label": "part.FCStd", "meta": {}}
    ).json()
    resp = client.patch(
        f"/nodes/{n['id']}", json={"meta": {"format": ".step", "bogus": "ignored"}}
    )
    assert resp.status_code == 200
    assert resp.json()["meta"]["format"] == ".step"
    assert "bogus" not in resp.json()["meta"]


def test_delete_nonexistent_node_is_a_noop(client):
    """Deleting an id with no matching node returns 204 rather than 404,
    matching the delete-is-idempotent semantics used elsewhere in the API."""
    resp = client.delete("/nodes/does-not-exist")
    assert resp.status_code == 204


def test_list_edges_by_to_id(client):
    n1 = client.post("/nodes", json={"type": "CADFile", "label": "cad"}).json()
    n2 = client.post("/nodes", json={"type": "SlicedFile", "label": "sliced"}).json()
    client.post(
        "/edges",
        json={"from_id": n1["id"], "to_id": n2["id"], "edge_type": "SLICED_TO"},
    )

    resp = client.get(f"/edges?to_id={n2['id']}")
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["to_id"] == n2["id"]


def test_delete_edge(client):
    n1 = client.post("/nodes", json={"type": "CADFile", "label": "cad"}).json()
    n2 = client.post("/nodes", json={"type": "SlicedFile", "label": "sliced"}).json()
    edge = client.post(
        "/edges",
        json={"from_id": n1["id"], "to_id": n2["id"], "edge_type": "SLICED_TO"},
    ).json()

    resp = client.delete(f"/edges/{edge['id']}")
    assert resp.status_code == 204
    assert client.get(f"/edges?from_id={n1['id']}").json() == []


def test_get_project_by_id(client):
    p = client.post("/nodes", json={"type": "Project", "label": "My Project"}).json()
    resp = client.get(f"/projects/{p['id']}")
    assert resp.status_code == 200
    assert resp.json()["label"] == "My Project"


def test_get_project_not_found(client):
    resp = client.get("/projects/nonexistent-project-id")
    assert resp.status_code == 404


def test_get_project_wrong_node_type(client):
    cad = client.post("/nodes", json={"type": "CADFile", "label": "lid.FCStd"}).json()
    resp = client.get(f"/projects/{cad['id']}")
    assert resp.status_code == 404


def test_project_build_plan_summary(client):
    project = client.post(
        "/nodes", json={"type": "Project", "label": "Hydro Tower"}
    ).json()
    part = client.post("/nodes", json={"type": "BuildPart", "label": "Lid"}).json()
    board = client.post(
        "/nodes", json={"type": "PlannedBoard", "label": "lid-a.3mf"}
    ).json()
    gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "lid-a_001.gcode"}
    ).json()
    sliced = client.post(
        "/nodes", json={"type": "SlicedFile", "label": "lid-a.3mf"}
    ).json()
    print_ = client.post(
        "/nodes",
        json={"type": "Print", "label": "Print #1", "meta": {"result": "success"}},
    ).json()

    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": project["id"],
            "edge_type": "REALIZED_BY",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": board["id"],
            "edge_type": "REQUIRES_BOARD",
            "props": {"sequence": 1},
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": sliced["id"],
            "edge_type": "REFERENCES",
        },
    )
    client.post(
        "/edges",
        json={"from_id": board["id"], "to_id": gcode["id"], "edge_type": "TARGETS"},
    )
    client.post(
        "/edges",
        json={
            "from_id": sliced["id"],
            "to_id": gcode["id"],
            "edge_type": "EXPORTED_TO",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": gcode["id"],
            "to_id": print_["id"],
            "edge_type": "PRINTED_AS",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": print_["id"],
            "to_id": board["id"],
            "edge_type": "SATISFIES_PLAN",
        },
    )

    resp = client.get(f"/projects/{project['id']}/build-plan")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_parts"] == 1
    assert body["complete_boards"] == 1
    assert body["parts"][0]["part_label"] == "Lid"
    assert body["parts"][0]["boards"][0]["gcode_file_label"] == "lid-a_001.gcode"
    assert body["parts"][0]["sliced_file_references"][0]["label"] == "lid-a.3mf"


def test_project_build_plan_repeated_copies_need_separate_successes(client):
    project = client.post(
        "/nodes", json={"type": "Project", "label": "Hydro Tower"}
    ).json()
    part = client.post("/nodes", json={"type": "BuildPart", "label": "Base"}).json()
    board_a = client.post(
        "/nodes", json={"type": "PlannedBoard", "label": "base_001.gcode #1"}
    ).json()
    board_b = client.post(
        "/nodes", json={"type": "PlannedBoard", "label": "base_001.gcode #2"}
    ).json()
    gcode_a = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "base_001-a.gcode"}
    ).json()
    gcode_b = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "base_001-b.gcode"}
    ).json()
    sliced_a = client.post(
        "/nodes", json={"type": "SlicedFile", "label": "base_001-a.3mf"}
    ).json()
    sliced_b = client.post(
        "/nodes", json={"type": "SlicedFile", "label": "base_001-b.3mf"}
    ).json()
    print_ = client.post(
        "/nodes",
        json={"type": "Print", "label": "Print #1", "meta": {"result": "success"}},
    ).json()

    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": project["id"],
            "edge_type": "REALIZED_BY",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": board_a["id"],
            "edge_type": "REQUIRES_BOARD",
            "props": {"sequence": 1},
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": board_b["id"],
            "edge_type": "REQUIRES_BOARD",
            "props": {"sequence": 2},
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": board_a["id"],
            "to_id": gcode_a["id"],
            "edge_type": "TARGETS",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": board_b["id"],
            "to_id": gcode_b["id"],
            "edge_type": "TARGETS",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": sliced_a["id"],
            "to_id": gcode_a["id"],
            "edge_type": "EXPORTED_TO",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": sliced_b["id"],
            "to_id": gcode_b["id"],
            "edge_type": "EXPORTED_TO",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": gcode_a["id"],
            "to_id": print_["id"],
            "edge_type": "PRINTED_AS",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": print_["id"],
            "to_id": board_a["id"],
            "edge_type": "SATISFIES_PLAN",
        },
    )

    resp = client.get(f"/projects/{project['id']}/build-plan")
    assert resp.status_code == 200
    body = resp.json()
    assert body["complete_boards"] == 1
    assert body["total_boards"] == 2
    assert body["parts"][0]["boards"][0]["completed"] is True
    assert body["parts"][0]["boards"][1]["completed"] is False


def test_planned_board_log_context_prefills_project_and_gcode_file(client):
    project = client.post(
        "/nodes", json={"type": "Project", "label": "Hydro Tower"}
    ).json()
    part = client.post("/nodes", json={"type": "BuildPart", "label": "Lid"}).json()
    board = client.post(
        "/nodes", json={"type": "PlannedBoard", "label": "lid-a_001.gcode"}
    ).json()
    gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "lid-a_001.gcode"}
    ).json()

    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": project["id"],
            "edge_type": "REALIZED_BY",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": board["id"],
            "edge_type": "REQUIRES_BOARD",
            "props": {"sequence": 1},
        },
    )
    client.post(
        "/edges",
        json={"from_id": board["id"], "to_id": gcode["id"], "edge_type": "TARGETS"},
    )

    resp = client.get(f"/planned-boards/{board['id']}/log-context")
    assert resp.status_code == 200
    body = resp.json()
    assert body["project_label"] == "Hydro Tower"
    assert body["build_part_label"] == "Lid"
    assert body["gcode_file_id"] == gcode["id"]
    assert body["gcode_file_label"] == "lid-a_001.gcode"


def test_project_build_plan_404s_for_missing_project(client):
    resp = client.get("/projects/does-not-exist/build-plan")
    assert resp.status_code == 404


def test_project_build_plan_404s_for_wrong_node_type(client):
    """A node id that exists but isn't a Project also 404s, not a type
    error, when requesting its build plan."""
    part = client.post("/nodes", json={"type": "BuildPart", "label": "Lid"}).json()
    resp = client.get(f"/projects/{part['id']}/build-plan")
    assert resp.status_code == 404
    assert "Not a Project node" in resp.json()["detail"]


def test_planned_board_log_context_404s_for_missing_board(client):
    resp = client.get("/planned-boards/does-not-exist/log-context")
    assert resp.status_code == 404


def test_planned_board_log_context_404s_for_wrong_node_type(client):
    """A node id that exists but isn't a PlannedBoard is also a 404, not
    a type error."""
    project = client.post(
        "/nodes", json={"type": "Project", "label": "Hydro Tower"}
    ).json()
    resp = client.get(f"/planned-boards/{project['id']}/log-context")
    assert resp.status_code == 404
    assert "Not a PlannedBoard node" in resp.json()["detail"]


def test_planned_board_log_context_rejects_ambiguous_target_cardinality(client):
    _, part, board, first_gcode = _create_planning_fixture(client)
    second_gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "lid-b.gcode"}
    ).json()
    assert (
        client.post(
            "/edges",
            json={
                "from_id": part["id"],
                "to_id": board["id"],
                "edge_type": "REQUIRES_BOARD",
                "props": {"sequence": 1},
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/edges",
            json={
                "from_id": board["id"],
                "to_id": first_gcode["id"],
                "edge_type": "TARGETS",
            },
        ).status_code
        == 201
    )

    import lineage.api as api_mod

    api_mod._conn.execute(
        """INSERT INTO edges (id, from_id, to_id, edge_type, props)
           VALUES (?, ?, ?, ?, ?)""",
        ("duplicate-target", board["id"], second_gcode["id"], "TARGETS", "{}"),
    )
    api_mod._conn.commit()

    resp = client.get(f"/planned-boards/{board['id']}/log-context")
    assert resp.status_code == 409
    assert "Ambiguous PlannedBoard TARGETS" in resp.json()["detail"]


def test_build_plan_skips_dangling_edge_targets(client):
    """Edges that reference a node id with no matching row (e.g. inserted
    out-of-band, or left behind by a partial write) must be skipped rather
    than raising, so a single bad edge can't break the whole build plan."""
    project = client.post(
        "/nodes", json={"type": "Project", "label": "Hydro Tower"}
    ).json()
    part = client.post("/nodes", json={"type": "BuildPart", "label": "Lid"}).json()
    board = client.post(
        "/nodes", json={"type": "PlannedBoard", "label": "lid-a.gcode"}
    ).json()

    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": project["id"],
            "edge_type": "REALIZED_BY",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": board["id"],
            "edge_type": "REQUIRES_BOARD",
            "props": {"sequence": 1},
        },
    )

    import lineage.api as api_mod

    def _raw_edge(edge_id, from_id, to_id, edge_type):
        # FK enforcement (ON DELETE CASCADE) would normally prevent an edge
        # from referencing a nonexistent node; temporarily disabling it lets
        # us simulate an out-of-band write that left a dangling reference.
        api_mod._conn.execute("PRAGMA foreign_keys = OFF")
        api_mod._conn.execute(
            """INSERT INTO edges (id, from_id, to_id, edge_type, props)
               VALUES (?, ?, ?, ?, ?)""",
            (edge_id, from_id, to_id, edge_type, "{}"),
        )
        api_mod._conn.commit()
        api_mod._conn.execute("PRAGMA foreign_keys = ON")

    # Dangling SATISFIES_PLAN: a Print id that has no corresponding node.
    _raw_edge(
        "dangling-satisfies-plan", "missing-print-id", board["id"], "SATISFIES_PLAN"
    )
    # Dangling REFERENCES: a SlicedFile id that has no corresponding node.
    _raw_edge("dangling-references", part["id"], "missing-sliced-file-id", "REFERENCES")
    # Dangling REALIZED_BY: a BuildPart id that has no corresponding node.
    _raw_edge("dangling-realized-by", "missing-part-id", project["id"], "REALIZED_BY")

    resp = client.get(f"/projects/{project['id']}/build-plan")
    assert resp.status_code == 200
    body = resp.json()
    part_labels = [p["part_label"] for p in body["parts"]]
    assert part_labels == ["Lid"]
    assert body["parts"][0]["sliced_file_references"] == []
    assert body["parts"][0]["boards"][0]["completed"] is False


def test_project_build_plan_completion_uses_created_at_not_meta_date(client):
    """First successful print should be picked by creation order, not by the
    free-text meta.date field, so editing a date can't change which print
    "counts" as completing a board."""
    project = client.post(
        "/nodes", json={"type": "Project", "label": "Hydro Tower"}
    ).json()
    part = client.post("/nodes", json={"type": "BuildPart", "label": "Lid"}).json()
    board = client.post(
        "/nodes", json={"type": "PlannedBoard", "label": "lid-a.3mf"}
    ).json()
    gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "lid-a_001.gcode"}
    ).json()
    sliced = client.post(
        "/nodes", json={"type": "SlicedFile", "label": "lid-a.3mf"}
    ).json()

    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": project["id"],
            "edge_type": "REALIZED_BY",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": board["id"],
            "edge_type": "REQUIRES_BOARD",
            "props": {"sequence": 1},
        },
    )
    client.post(
        "/edges",
        json={"from_id": board["id"], "to_id": gcode["id"], "edge_type": "TARGETS"},
    )
    client.post(
        "/edges",
        json={
            "from_id": sliced["id"],
            "to_id": gcode["id"],
            "edge_type": "EXPORTED_TO",
        },
    )

    # Created second, but has an earlier meta.date than the first print.
    print_first_created = client.post(
        "/nodes",
        json={
            "type": "Print",
            "label": "Print created first",
            "meta": {"result": "success", "date": "2099-01-01"},
        },
    ).json()
    print_second_created = client.post(
        "/nodes",
        json={
            "type": "Print",
            "label": "Print created second",
            "meta": {"result": "success", "date": "2000-01-01"},
        },
    ).json()

    for print_ in (print_first_created, print_second_created):
        client.post(
            "/edges",
            json={
                "from_id": gcode["id"],
                "to_id": print_["id"],
                "edge_type": "PRINTED_AS",
            },
        )

    client.post(
        "/edges",
        json={
            "from_id": print_first_created["id"],
            "to_id": board["id"],
            "edge_type": "SATISFIES_PLAN",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": print_second_created["id"],
            "to_id": board["id"],
            "edge_type": "SATISFIES_PLAN",
        },
    )

    resp = client.get(f"/projects/{project['id']}/build-plan")
    assert resp.status_code == 200
    body = resp.json()
    board_summary = body["parts"][0]["boards"][0]
    assert board_summary["completed"] is True
    assert board_summary["successful_print_id"] == print_first_created["id"]


def test_project_build_plan_fail_and_partial_prints_do_not_complete_board(client):
    """A board is only complete once a *successful* linked print exists.
    Linking `fail`/`partial` result prints via SATISFIES_PLAN must leave the
    board pending — this guards against a broadened truthiness check (e.g.
    `if node.meta.get("result")`) silently marking any linked print as a
    completion regardless of outcome."""
    project = client.post(
        "/nodes", json={"type": "Project", "label": "Hydro Tower"}
    ).json()
    part = client.post("/nodes", json={"type": "BuildPart", "label": "Lid"}).json()
    board = client.post(
        "/nodes", json={"type": "PlannedBoard", "label": "lid-a_001.gcode"}
    ).json()
    gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "lid-a_001.gcode"}
    ).json()

    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": project["id"],
            "edge_type": "REALIZED_BY",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": board["id"],
            "edge_type": "REQUIRES_BOARD",
            "props": {"sequence": 1},
        },
    )
    client.post(
        "/edges",
        json={"from_id": board["id"], "to_id": gcode["id"], "edge_type": "TARGETS"},
    )

    failed_print = client.post(
        "/nodes",
        json={"type": "Print", "label": "Failed attempt", "meta": {"result": "fail"}},
    ).json()
    partial_print = client.post(
        "/nodes",
        json={
            "type": "Print",
            "label": "Partial attempt",
            "meta": {"result": "partial"},
        },
    ).json()

    client.post(
        "/edges",
        json={
            "from_id": failed_print["id"],
            "to_id": board["id"],
            "edge_type": "SATISFIES_PLAN",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": partial_print["id"],
            "to_id": board["id"],
            "edge_type": "SATISFIES_PLAN",
        },
    )

    resp = client.get(f"/projects/{project['id']}/build-plan")
    assert resp.status_code == 200
    body = resp.json()
    board_summary = body["parts"][0]["boards"][0]
    assert board_summary["completed"] is False
    assert board_summary["successful_print_id"] is None
    assert body["complete_boards"] == 0


def test_fulfillment_consumer_parity_for_agent_summary_and_burndown(client):
    """Semantic-agent detail and API burndown share identical decisions."""
    import lineage.api as api_mod
    from lineage.semantic_queries import get_project_execution_status

    project = client.post(
        "/nodes", json={"type": "Project", "label": "Parity project"}
    ).json()
    part = client.post(
        "/nodes", json={"type": "BuildPart", "label": "Parity part"}
    ).json()
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": project["id"],
            "edge_type": "REALIZED_BY",
        },
    )

    boards = []
    for sequence, label in enumerate(("complete", "attempted", "unstarted"), 1):
        board = client.post(
            "/nodes", json={"type": "PlannedBoard", "label": f"{label} board"}
        ).json()
        gcode = client.post(
            "/nodes", json={"type": "GCodeFile", "label": f"{label}.gcode"}
        ).json()
        client.post(
            "/edges",
            json={
                "from_id": part["id"],
                "to_id": board["id"],
                "edge_type": "REQUIRES_BOARD",
                "props": {"sequence": sequence},
            },
        )
        client.post(
            "/edges",
            json={
                "from_id": board["id"],
                "to_id": gcode["id"],
                "edge_type": "TARGETS",
            },
        )
        boards.append((board, gcode))

    for result, (board, gcode) in zip(("success", "fail"), boards, strict=False):
        print_ = client.post(
            "/nodes",
            json={
                "type": "Print",
                "label": f"{result} print",
                "meta": {"result": result},
            },
        ).json()
        client.post(
            "/edges",
            json={
                "from_id": gcode["id"],
                "to_id": print_["id"],
                "edge_type": "PRINTED_AS",
            },
        )
        client.post(
            "/edges",
            json={
                "from_id": print_["id"],
                "to_id": board["id"],
                "edge_type": "SATISFIES_PLAN",
            },
        )

    execution = get_project_execution_status(api_mod._conn, project["id"])
    response = client.get(f"/projects/{project['id']}/build-plan")

    assert response.status_code == 200
    summary = response.json()
    summary_boards = {
        board["board_id"]: board
        for part_summary in summary["parts"]
        for board in part_summary["boards"]
    }
    assert {board.board.id: board.completed for board in execution.boards} == {
        board_id: board["completed"] for board_id, board in summary_boards.items()
    }
    assert summary["complete_boards"] == execution.satisfied_count
    assert execution.completed_count == execution.satisfied_count
    assert summary["total_boards"] == execution.total_count
    assert execution.total_count == (
        execution.satisfied_count
        + execution.attempted_count
        + execution.unstarted_count
    )
    assert len(execution.incomplete_boards) == (
        execution.attempted_count + execution.unstarted_count
    )
    assert execution.incomplete_count == len(execution.incomplete_boards)


def test_build_plan_part_references_single_sliced_file_master(client):
    project = client.post(
        "/nodes", json={"type": "Project", "label": "Hydro Tower"}
    ).json()
    part = client.post("/nodes", json={"type": "BuildPart", "label": "Rollers"}).json()
    sliced = client.post(
        "/nodes", json={"type": "SlicedFile", "label": "rollers.3mf"}
    ).json()

    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": project["id"],
            "edge_type": "REALIZED_BY",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": sliced["id"],
            "edge_type": "REFERENCES",
        },
    )

    resp = client.get(f"/projects/{project['id']}/build-plan")
    assert resp.status_code == 200
    body = resp.json()
    part_summary = body["parts"][0]
    assert len(part_summary["sliced_file_references"]) == 1
    assert part_summary["sliced_file_references"][0]["label"] == "rollers.3mf"
    # A reference-only master with no planned boards yet is not an error and
    # is excluded from burndown counts.
    assert part_summary["total_boards"] == 0
    assert part_summary["complete_boards"] == 0


def test_build_plan_part_references_multiple_sliced_file_masters(client):
    project = client.post(
        "/nodes", json={"type": "Project", "label": "Hydro Tower"}
    ).json()
    part = client.post(
        "/nodes", json={"type": "BuildPart", "label": "Spool Warehouse Upgrade"}
    ).json()
    sliced_a = client.post(
        "/nodes", json={"type": "SlicedFile", "label": "spool_warehouse_v4.3mf"}
    ).json()
    sliced_b = client.post(
        "/nodes", json={"type": "SlicedFile", "label": "spool_warehouse_v4_os.3mf"}
    ).json()

    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": project["id"],
            "edge_type": "REALIZED_BY",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": sliced_a["id"],
            "edge_type": "REFERENCES",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": sliced_b["id"],
            "edge_type": "REFERENCES",
        },
    )

    resp = client.get(f"/projects/{project['id']}/build-plan")
    assert resp.status_code == 200
    body = resp.json()
    labels = {ref["label"] for ref in body["parts"][0]["sliced_file_references"]}
    assert labels == {"spool_warehouse_v4.3mf", "spool_warehouse_v4_os.3mf"}


def test_build_plan_references_excluded_from_lineage_traversal(client):
    """BuildPart--REFERENCES-->SlicedFile is planning-only and must not
    appear in normal artifact lineage traversal."""
    project = client.post(
        "/nodes", json={"type": "Project", "label": "Hydro Tower"}
    ).json()
    part = client.post("/nodes", json={"type": "BuildPart", "label": "Rollers"}).json()
    sliced = client.post(
        "/nodes", json={"type": "SlicedFile", "label": "rollers.3mf"}
    ).json()
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": project["id"],
            "edge_type": "REALIZED_BY",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": sliced["id"],
            "edge_type": "REFERENCES",
        },
    )

    resp = client.get(f"/nodes/{sliced['id']}/lineage?depth=2")
    assert resp.status_code == 200
    labels = {n["label"] for n in resp.json()["nodes"]}
    assert "Rollers" not in labels


def test_project_status_valid_values(client):
    for status in ProjectStatus:
        resp = client.post(
            "/nodes",
            json={
                "type": "Project",
                "label": f"proj-{status.value}",
                "meta": {"status": status.value},
            },
        )
        assert resp.status_code == 201, f"Expected 201 for status={status.value}"
        assert resp.json()["meta"]["status"] == status.value


def test_project_status_invalid_rejected(client):
    resp = client.post(
        "/nodes",
        json={"type": "Project", "label": "bad", "meta": {"status": "winging it"}},
    )
    assert resp.status_code == 422


def test_project_status_default_is_planned(client):
    resp = client.post("/nodes", json={"type": "Project", "label": "no-status"})
    assert resp.status_code == 201
    assert resp.json()["meta"]["status"] == "planned"


def test_project_statuses_endpoint(client):
    resp = client.get("/meta/project-statuses")
    assert resp.status_code == 200
    statuses = resp.json()
    assert len(statuses) == 5
    values = [s["value"] for s in statuses]
    assert values == ["planned", "in_progress", "blocked", "paused", "complete"]
    assert all("label" in s for s in statuses)


def test_tags_endpoint_lists_all_node_types_sorted_and_deduplicated(client):
    client.post(
        "/nodes",
        json={
            "type": "Project",
            "label": "Tagged project",
            "tags": ["tpu", "fdm", "fdm", ""],
        },
    )
    client.post(
        "/nodes",
        json={
            "type": "CADFile",
            "label": "tagged.FCStd",
            "tags": ["petg", "fdm"],
        },
    )
    client.post(
        "/nodes",
        json={"type": "Print", "label": "Untagged", "tags": ["", "   "]},
    )

    resp = client.get("/meta/tags")

    assert resp.status_code == 200
    assert resp.json() == ["fdm", "petg", "tpu"]


def test_tags_endpoint_empty_catalog(client):
    client.post("/nodes", json={"type": "Project", "label": "Untagged"})

    resp = client.get("/meta/tags")

    assert resp.status_code == 200
    assert resp.json() == []


def test_patch_project_tags_round_trip_and_update_catalog(client):
    project = client.post(
        "/nodes",
        json={
            "type": "Project",
            "label": "Tag editing",
            "tags": ["shared", "project-old"],
        },
    ).json()
    client.post(
        "/nodes",
        json={"type": "CADFile", "label": "shared.FCStd", "tags": ["shared"]},
    )

    resp = client.patch(
        f"/nodes/{project['id']}",
        json={"tags": ["shared", "project-new"]},
    )

    assert resp.status_code == 200
    assert resp.json()["tags"] == ["shared", "project-new"]
    assert client.get(f"/projects/{project['id']}").json()["tags"] == [
        "shared",
        "project-new",
    ]
    assert client.get("/meta/tags").json() == ["project-new", "shared"]


def test_print_planned_time_round_trips(client):
    resp = client.post(
        "/nodes",
        json={
            "type": "Print",
            "label": "test print",
            "meta": {"planned_time_s": 3600, "result": "success"},
        },
    )
    assert resp.status_code == 201
    assert resp.json()["meta"]["planned_time_s"] == 3600


def test_print_without_planned_time_returns_null(client):
    resp = client.post(
        "/nodes",
        json={"type": "Print", "label": "old print", "meta": {"result": "success"}},
    )
    assert resp.status_code == 201
    assert resp.json()["meta"]["planned_time_s"] is None


# ---------------------------------------------------------------------------
# FilamentSpool auto-index tests
# ---------------------------------------------------------------------------


def test_spool_index_assigned_on_first_create(client):
    resp = client.post(
        "/nodes",
        json={
            "type": "FilamentSpool",
            "label": "Bambu PLA White",
            "meta": {"brand": "Bambu", "material": "PLA", "color": "White"},
        },
    )
    assert resp.status_code == 201
    assert resp.json()["meta"]["spool_index"] == 1


def test_spool_index_increments_per_triple(client):
    client.post(
        "/nodes",
        json={
            "type": "FilamentSpool",
            "label": "Bambu PLA White",
            "meta": {"brand": "Bambu", "material": "PLA", "color": "White"},
        },
    )
    resp = client.post(
        "/nodes",
        json={
            "type": "FilamentSpool",
            "label": "Bambu PLA White",
            "meta": {"brand": "Bambu", "material": "PLA", "color": "White"},
        },
    )
    assert resp.status_code == 201
    assert resp.json()["meta"]["spool_index"] == 2


def test_spool_index_resets_for_different_triple(client):
    client.post(
        "/nodes",
        json={
            "type": "FilamentSpool",
            "label": "Bambu PLA White",
            "meta": {"brand": "Bambu", "material": "PLA", "color": "White"},
        },
    )
    client.post(
        "/nodes",
        json={
            "type": "FilamentSpool",
            "label": "Bambu PLA White",
            "meta": {"brand": "Bambu", "material": "PLA", "color": "White"},
        },
    )
    resp = client.post(
        "/nodes",
        json={
            "type": "FilamentSpool",
            "label": "Bambu PLA Gray",
            "meta": {"brand": "Bambu", "material": "PLA", "color": "Gray"},
        },
    )
    assert resp.status_code == 201
    assert resp.json()["meta"]["spool_index"] == 1


def test_spool_index_blank_triple_starts_at_one(client):
    resp = client.post(
        "/nodes", json={"type": "FilamentSpool", "label": "Unknown Spool", "meta": {}}
    )
    assert resp.status_code == 201
    assert resp.json()["meta"]["spool_index"] == 1


def test_spool_index_computation_handles_out_of_order_existing_indexes(client):
    """The max-index scan must keep scanning every matching row rather than
    stopping at the first one, even when an earlier-inserted spool happens
    to carry a lower explicit spool_index than one inserted after it."""
    # Explicit spool_index values bypass the auto-increment path entirely,
    # letting us seed rows out of numeric order.
    client.post(
        "/nodes",
        json={
            "type": "FilamentSpool",
            "label": "Bambu PLA White #5",
            "meta": {
                "brand": "Bambu",
                "material": "PLA",
                "color": "White",
                "spool_index": 5,
            },
        },
    )
    client.post(
        "/nodes",
        json={
            "type": "FilamentSpool",
            "label": "Bambu PLA White #2",
            "meta": {
                "brand": "Bambu",
                "material": "PLA",
                "color": "White",
                "spool_index": 2,
            },
        },
    )
    resp = client.post(
        "/nodes",
        json={
            "type": "FilamentSpool",
            "label": "Bambu PLA White (auto)",
            "meta": {"brand": "Bambu", "material": "PLA", "color": "White"},
        },
    )
    assert resp.status_code == 201
    assert resp.json()["meta"]["spool_index"] == 6


# ---------------------------------------------------------------------------
# USED_SPOOL edge sequence prop tests
# ---------------------------------------------------------------------------


def test_used_spool_edge_sequence_round_trips(client):
    spool = client.post(
        "/nodes",
        json={
            "type": "FilamentSpool",
            "label": "Bambu PLA White",
            "meta": {"brand": "Bambu", "material": "PLA", "color": "White"},
        },
    ).json()
    print_ = client.post(
        "/nodes", json={"type": "Print", "label": "test print", "meta": {}}
    ).json()
    resp = client.post(
        "/edges",
        json={
            "from_id": print_["id"],
            "to_id": spool["id"],
            "edge_type": "USED_SPOOL",
            "props": {"sequence": 2},
        },
    )
    assert resp.status_code == 201
    assert resp.json()["props"]["sequence"] == 2


def test_used_spool_edge_without_sequence_is_valid(client):
    spool = client.post(
        "/nodes", json={"type": "FilamentSpool", "label": "Bambu PLA White", "meta": {}}
    ).json()
    print_ = client.post(
        "/nodes", json={"type": "Print", "label": "test print", "meta": {}}
    ).json()
    resp = client.post(
        "/edges",
        json={"from_id": print_["id"], "to_id": spool["id"], "edge_type": "USED_SPOOL"},
    )
    assert resp.status_code == 201
    assert resp.json()["props"] == {}


def test_multi_spool_lineage(client):
    spool1 = client.post(
        "/nodes", json={"type": "FilamentSpool", "label": "Spool A", "meta": {}}
    ).json()
    spool2 = client.post(
        "/nodes", json={"type": "FilamentSpool", "label": "Spool B", "meta": {}}
    ).json()
    print_ = client.post(
        "/nodes", json={"type": "Print", "label": "two-spool print", "meta": {}}
    ).json()
    client.post(
        "/edges",
        json={
            "from_id": print_["id"],
            "to_id": spool1["id"],
            "edge_type": "USED_SPOOL",
            "props": {"sequence": 1},
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": print_["id"],
            "to_id": spool2["id"],
            "edge_type": "USED_SPOOL",
            "props": {"sequence": 2},
        },
    )

    resp = client.get(f"/nodes/{print_['id']}/lineage?depth=2")
    assert resp.status_code == 200
    labels = {n["label"] for n in resp.json()["nodes"]}
    assert "Spool A" in labels
    assert "Spool B" in labels


def test_delete_build_part_cascades_to_planned_boards(client):
    """Deleting a BuildPart must not orphan its PlannedBoard children.
    SQLite's ON DELETE CASCADE on the edges table only removes the deleted
    node's own edges, not other nodes — the API must explicitly delete owned
    PlannedBoard nodes so they (and their TARGETS/SATISFIES_PLAN edges) are
    fully cleaned up, not left dangling with no parent."""
    project = client.post(
        "/nodes", json={"type": "Project", "label": "Hydro Tower"}
    ).json()
    part = client.post("/nodes", json={"type": "BuildPart", "label": "Lid"}).json()
    board = client.post(
        "/nodes", json={"type": "PlannedBoard", "label": "lid-a.3mf"}
    ).json()
    gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "lid-a.gcode"}
    ).json()

    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": project["id"],
            "edge_type": "REALIZED_BY",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": board["id"],
            "edge_type": "REQUIRES_BOARD",
            "props": {"sequence": 1},
        },
    )
    client.post(
        "/edges",
        json={"from_id": board["id"], "to_id": gcode["id"], "edge_type": "TARGETS"},
    )

    resp = client.delete(f"/nodes/{part['id']}")
    assert resp.status_code == 204

    # The part itself is gone.
    assert client.get(f"/nodes/{part['id']}").status_code == 404
    # Its planned board child must be deleted too, not left orphaned.
    assert client.get(f"/nodes/{board['id']}").status_code == 404
    # The unrelated GCodeFile it targeted is untouched.
    assert client.get(f"/nodes/{gcode['id']}").status_code == 200


def test_delete_build_part_cascades_multiple_planned_boards(client):
    """When a BuildPart owns more than one PlannedBoard, every one of them
    must be cascade-deleted, not just the first."""
    part = client.post("/nodes", json={"type": "BuildPart", "label": "Lid"}).json()
    board_a = client.post(
        "/nodes", json={"type": "PlannedBoard", "label": "lid-a.gcode"}
    ).json()
    board_b = client.post(
        "/nodes", json={"type": "PlannedBoard", "label": "lid-b.gcode"}
    ).json()

    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": board_a["id"],
            "edge_type": "REQUIRES_BOARD",
            "props": {"sequence": 1},
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": board_b["id"],
            "edge_type": "REQUIRES_BOARD",
            "props": {"sequence": 2},
        },
    )

    resp = client.delete(f"/nodes/{part['id']}")
    assert resp.status_code == 204
    assert client.get(f"/nodes/{board_a['id']}").status_code == 404
    assert client.get(f"/nodes/{board_b['id']}").status_code == 404


def test_delete_build_part_skips_requires_board_edge_to_wrong_node_type(client):
    """A REQUIRES_BOARD edge pointing at a node that isn't a PlannedBoard
    (which normal API validation prevents, but a raw/legacy row could still
    produce) must be skipped during cascade delete rather than deleted or
    causing an error, while a sibling edge to a real PlannedBoard is still
    cascaded."""
    part = client.post("/nodes", json={"type": "BuildPart", "label": "Lid"}).json()
    board = client.post(
        "/nodes", json={"type": "PlannedBoard", "label": "lid-a.gcode"}
    ).json()
    not_a_board = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "not-a-board.gcode"}
    ).json()

    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": board["id"],
            "edge_type": "REQUIRES_BOARD",
            "props": {"sequence": 1},
        },
    )

    import lineage.api as api_mod

    # Bypass API-level validation to simulate a REQUIRES_BOARD edge whose
    # target is not actually a PlannedBoard.
    api_mod._conn.execute(
        """INSERT INTO edges (id, from_id, to_id, edge_type, props)
           VALUES (?, ?, ?, ?, ?)""",
        ("bad-requires-board", part["id"], not_a_board["id"], "REQUIRES_BOARD", "{}"),
    )
    api_mod._conn.commit()

    resp = client.delete(f"/nodes/{part['id']}")
    assert resp.status_code == 204
    assert client.get(f"/nodes/{board['id']}").status_code == 404
    # The wrongly-typed target must be untouched, not deleted.
    assert client.get(f"/nodes/{not_a_board['id']}").status_code == 200


def test_delete_project_without_build_plan_deletes_directly(client):
    """A Project with no REALIZED_BY edges has no build plan, so DELETE
    succeeds immediately without requiring cascade_build_plan."""
    project = client.post(
        "/nodes", json={"type": "Project", "label": "Empty Project"}
    ).json()
    resp = client.delete(f"/nodes/{project['id']}")
    assert resp.status_code == 204
    assert client.get(f"/nodes/{project['id']}").status_code == 404


def test_project_cascade_delete_skips_node_missing_from_in_memory_graph(client):
    """delete_project_with_build_plan may report a deleted id that was never
    synced into the in-memory graph (e.g. added out-of-band); the cascade
    must skip the graph removal for that id instead of raising, while still
    removing everything else."""
    project, part, board, _ = _create_planning_fixture(client)
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": project["id"],
            "edge_type": "REALIZED_BY",
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": board["id"],
            "edge_type": "REQUIRES_BOARD",
            "props": {"sequence": 1},
        },
    )

    import lineage.api as api_mod

    # Simulate the board node having fallen out of sync with the in-memory
    # graph even though it still exists in the database.
    api_mod._graph._g.remove_node(board["id"])

    resp = client.delete(f"/nodes/{project['id']}?cascade_build_plan=true")
    assert resp.status_code == 204
    assert client.get(f"/nodes/{project['id']}").status_code == 404
    assert client.get(f"/nodes/{part['id']}").status_code == 404
    assert client.get(f"/nodes/{board['id']}").status_code == 404


def _create_planning_fixture(client):
    project = client.post(
        "/nodes", json={"type": "Project", "label": "Hydro Tower"}
    ).json()
    part = client.post("/nodes", json={"type": "BuildPart", "label": "Lid"}).json()
    board = client.post(
        "/nodes", json={"type": "PlannedBoard", "label": "lid-a.gcode"}
    ).json()
    gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "lid-a.gcode"}
    ).json()
    return project, part, board, gcode


def _create_print_execution_fixture(client, result="fail"):
    original_gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "original.gcode"}
    ).json()
    replacement_gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "replacement.gcode"}
    ).json()
    print_ = client.post(
        "/nodes",
        json={
            "type": "Print",
            "label": "Original attempt",
            "meta": {
                "date": "2026-09-07",
                "printer": "P1S",
                "result": result,
                "notes": "Original notes",
            },
            "tags": ["original"],
        },
    ).json()
    edge = client.post(
        "/edges",
        json={
            "from_id": original_gcode["id"],
            "to_id": print_["id"],
            "edge_type": "PRINTED_AS",
        },
    ).json()
    return original_gcode, replacement_gcode, print_, edge


def _assert_graph_matches_database(db_path):
    import lineage.api as api_mod

    conn = get_connection(db_path)
    try:
        expected_nodes = {node.id for node in list_nodes(conn, limit=100_000)}
        expected_edges = {
            (edge.id, edge.from_id, edge.to_id, edge.edge_type.value)
            for edge in get_edges(conn)
        }
    finally:
        conn.close()

    cached_edges = {
        (data["id"], from_id, to_id, data["edge_type"])
        for from_id, to_id, data in api_mod._graph._g.edges(data=True)
    }
    assert set(api_mod._graph._g.nodes) == expected_nodes
    assert cached_edges == expected_edges


def test_print_execution_update_rolls_back_metadata_and_edge_on_insert_failure(client):
    original_gcode, replacement_gcode, print_, original_edge = (
        _create_print_execution_fixture(client)
    )

    import lineage.api as api_mod

    api_mod._conn.execute(
        """CREATE TRIGGER abort_execution_replacement BEFORE INSERT ON edges
           WHEN NEW.edge_type = 'PRINTED_AS'
           BEGIN SELECT RAISE(ABORT, 'injected execution insert failure'); END"""
    )
    api_mod._conn.commit()

    response = client.patch(
        f"/prints/{print_['id']}/execution",
        json={
            "gcode_file_id": replacement_gcode["id"],
            "label": "Updated attempt",
            "meta": {"result": "partial", "notes": "Updated notes"},
            "tags": ["updated"],
        },
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "Could not update Print execution"

    assert client.get(f"/nodes/{print_['id']}").json() == print_
    execution_edges = client.get(f"/edges?to_id={print_['id']}").json()
    assert execution_edges == [original_edge]
    assert (
        api_mod._graph._g[original_gcode["id"]][print_["id"]]["id"]
        == (original_edge["id"])
    )


@pytest.mark.parametrize("result", ["fail", "partial"])
def test_print_execution_update_rejects_successful_plan_with_different_gcode(
    client, result
):
    _, part, board, target_gcode = _create_planning_fixture(client)
    original_gcode, replacement_gcode, print_, _ = _create_print_execution_fixture(
        client, result
    )
    for from_id, to_id, edge_type, props in (
        (part["id"], board["id"], "REQUIRES_BOARD", {"sequence": 1}),
        (board["id"], target_gcode["id"], "TARGETS", {}),
        (print_["id"], board["id"], "SATISFIES_PLAN", {}),
    ):
        assert (
            client.post(
                "/edges",
                json={
                    "from_id": from_id,
                    "to_id": to_id,
                    "edge_type": edge_type,
                    "props": props,
                },
            ).status_code
            == 201
        )

    allowed_change = client.patch(
        f"/prints/{print_['id']}/execution",
        json={
            "gcode_file_id": replacement_gcode["id"],
            "meta": {"notes": "Changed execution GCode"},
        },
    )
    assert allowed_change.status_code == 200
    allowed_body = allowed_change.json()
    assert allowed_body["print"]["meta"]["result"] == result
    assert allowed_body["printed_as_edge"]["from_id"] == replacement_gcode["id"]

    response = client.patch(
        f"/prints/{print_['id']}/execution",
        json={
            "gcode_file_id": replacement_gcode["id"],
            "meta": {"result": "success"},
        },
    )
    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Print GCodeFile does not match PlannedBoard target"
    )
    persisted_print = client.get(f"/nodes/{print_['id']}").json()
    assert persisted_print["meta"]["result"] == result
    assert persisted_print["meta"]["notes"] == "Changed execution GCode"
    assert client.get(f"/edges?to_id={print_['id']}").json() == [
        allowed_body["printed_as_edge"]
    ]
    assert client.get(f"/edges?from_id={original_gcode['id']}").json() == []


def test_print_execution_update_replaces_gcode_and_merges_print_metadata(client):
    original_gcode, replacement_gcode, print_, original_edge = (
        _create_print_execution_fixture(client)
    )

    response = client.patch(
        f"/prints/{print_['id']}/execution",
        json={
            "gcode_file_id": replacement_gcode["id"],
            "label": "Updated attempt",
            "meta": {
                "result": "partial",
                "actual_time_s": 3600,
                "notes": "Updated notes",
            },
            "tags": ["updated"],
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["print"]["label"] == "Updated attempt"
    assert body["print"]["tags"] == ["updated"]
    assert body["print"]["meta"]["date"] == "2026-09-07"
    assert body["print"]["meta"]["printer"] == "P1S"
    assert body["print"]["meta"]["result"] == "partial"
    assert body["print"]["meta"]["actual_time_s"] == 3600
    assert body["print"]["meta"]["notes"] == "Updated notes"
    assert body["printed_as_edge"]["from_id"] == replacement_gcode["id"]
    assert body["printed_as_edge"]["to_id"] == print_["id"]
    assert body["printed_as_edge"]["id"] != original_edge["id"]

    assert client.get(f"/edges?from_id={original_gcode['id']}").json() == []
    assert client.get(f"/edges?to_id={print_['id']}").json() == [
        body["printed_as_edge"]
    ]

    import lineage.api as api_mod

    assert not api_mod._graph._g.has_edge(original_gcode["id"], print_["id"])
    assert (
        api_mod._graph._g[replacement_gcode["id"]][print_["id"]]["id"]
        == (body["printed_as_edge"]["id"])
    )


def test_print_execution_update_reuses_edge_for_same_gcode(client):
    original_gcode, _, print_, original_edge = _create_print_execution_fixture(client)

    response = client.patch(
        f"/prints/{print_['id']}/execution",
        json={
            "gcode_file_id": original_gcode["id"],
            "meta": {"result": "partial", "notes": "Same source"},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["printed_as_edge"] == original_edge
    assert body["print"]["meta"]["result"] == "partial"
    assert body["print"]["meta"]["notes"] == "Same source"
    assert client.get(f"/edges?to_id={print_['id']}").json() == [original_edge]

    import lineage.api as api_mod

    assert (
        api_mod._graph._g[original_gcode["id"]][print_["id"]]["id"]
        == (original_edge["id"])
    )


def test_print_execution_update_adds_missing_execution_edge(client):
    gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "recorded-later.gcode"}
    ).json()
    print_ = client.post(
        "/nodes",
        json={
            "type": "Print",
            "label": "Recorded without execution",
            "meta": {"date": "2026-09-07", "result": "fail"},
        },
    ).json()

    response = client.patch(
        f"/prints/{print_['id']}/execution",
        json={
            "gcode_file_id": gcode["id"],
            "meta": {"notes": "Execution source found"},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["print"]["meta"]["date"] == "2026-09-07"
    assert body["print"]["meta"]["result"] == "fail"
    assert body["printed_as_edge"]["from_id"] == gcode["id"]
    assert client.get(f"/edges?to_id={print_['id']}").json() == [
        body["printed_as_edge"]
    ]


def test_print_execution_update_rejects_missing_or_wrong_resource_types(client):
    gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "source.gcode"}
    ).json()
    not_a_print = client.post(
        "/nodes", json={"type": "CADFile", "label": "part.step"}
    ).json()
    not_a_gcode = client.post(
        "/nodes", json={"type": "SlicedFile", "label": "plate.3mf"}
    ).json()
    print_ = client.post("/nodes", json={"type": "Print", "label": "Attempt"}).json()

    cases = (
        ("missing-print", gcode["id"], 404, "Print not found"),
        (not_a_print["id"], gcode["id"], 404, "Not a Print node"),
        (print_["id"], "missing-gcode", 422, "Expected GCodeFile node"),
        (print_["id"], not_a_gcode["id"], 422, "Expected GCodeFile node"),
    )
    for print_id, gcode_file_id, status_code, detail in cases:
        response = client.patch(
            f"/prints/{print_id}/execution",
            json={"gcode_file_id": gcode_file_id},
        )
        assert response.status_code == status_code
        assert detail in response.json()["detail"]

    assert client.get(f"/edges?to_id={print_['id']}").json() == []


def test_print_execution_update_rejects_ambiguous_existing_execution_edges(client):
    original_gcode, replacement_gcode, print_, original_edge = (
        _create_print_execution_fixture(client)
    )

    import lineage.api as api_mod

    api_mod._conn.execute(
        """INSERT INTO edges (id, from_id, to_id, edge_type, props)
           VALUES (?, ?, ?, ?, ?)""",
        (
            "duplicate-print-execution",
            replacement_gcode["id"],
            print_["id"],
            "PRINTED_AS",
            "{}",
        ),
    )
    api_mod._conn.commit()

    response = client.patch(
        f"/prints/{print_['id']}/execution",
        json={
            "gcode_file_id": original_gcode["id"],
            "meta": {"result": "partial"},
        },
    )
    assert response.status_code == 409
    assert response.json()["detail"] == "Ambiguous Print PRINTED_AS relationship"
    assert client.get(f"/nodes/{print_['id']}").json() == print_
    assert {
        edge["id"] for edge in client.get(f"/edges?to_id={print_['id']}").json()
    } == {
        original_edge["id"],
        "duplicate-print-execution",
    }


def test_print_execution_update_rejects_invalid_merged_metadata_without_changes(client):
    original_gcode, replacement_gcode, print_, original_edge = (
        _create_print_execution_fixture(client)
    )

    response = client.patch(
        f"/prints/{print_['id']}/execution",
        json={
            "gcode_file_id": replacement_gcode["id"],
            "meta": {"date": ["not", "a", "date"]},
        },
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid Print metadata"
    assert client.get(f"/nodes/{print_['id']}").json() == print_
    assert client.get(f"/edges?to_id={print_['id']}").json() == [original_edge]
    assert client.get(f"/edges?from_id={replacement_gcode['id']}").json() == []


def test_print_execution_update_allows_successful_planned_target_gcode(client):
    _, part, board, target_gcode = _create_planning_fixture(client)
    original_gcode, _, print_, original_edge = _create_print_execution_fixture(
        client, "fail"
    )
    for from_id, to_id, edge_type, props in (
        (part["id"], board["id"], "REQUIRES_BOARD", {"sequence": 1}),
        (board["id"], target_gcode["id"], "TARGETS", {}),
        (print_["id"], board["id"], "SATISFIES_PLAN", {}),
    ):
        assert (
            client.post(
                "/edges",
                json={
                    "from_id": from_id,
                    "to_id": to_id,
                    "edge_type": edge_type,
                    "props": props,
                },
            ).status_code
            == 201
        )

    response = client.patch(
        f"/prints/{print_['id']}/execution",
        json={
            "gcode_file_id": target_gcode["id"],
            "meta": {"result": "success"},
        },
    )
    assert response.status_code == 200
    assert response.json()["print"]["meta"]["result"] == "success"
    assert response.json()["printed_as_edge"]["from_id"] == target_gcode["id"]
    assert response.json()["printed_as_edge"]["id"] != original_edge["id"]
    assert client.get(f"/edges?from_id={original_gcode['id']}").json() == []


def test_execution_update_materializes_response_before_edge_delete_sync(
    client, monkeypatch
):
    """A normal edge deletion cannot enter its graph sync until the execution
    update has materialized its response and synchronized its own graph change."""
    original_gcode, replacement_gcode, print_, _ = _create_print_execution_fixture(
        client
    )

    import lineage.api as api_mod
    import lineage.db as db_mod

    replacement_edge_id = "execution-edge-race"
    materializing_response = threading.Event()
    allow_response_materialization = threading.Event()
    deletion_attempted = threading.Event()
    deletion_sync_started = threading.Event()
    deletion_complete = threading.Event()
    update_errors = []
    update_result = {}

    original_get_node = db_mod.get_node

    def pause_while_materializing(conn, node_id):
        if node_id == print_["id"]:
            assert conn.in_transaction
            materializing_response.set()
            assert allow_response_materialization.wait(timeout=5)
        return original_get_node(conn, node_id)

    original_graph_delete = api_mod._graph.delete_edge

    def record_edge_sync(conn, edge_id):
        deletion_sync_started.set()
        return original_graph_delete(conn, edge_id)

    monkeypatch.setattr(uuid, "uuid4", lambda: replacement_edge_id)
    monkeypatch.setattr(db_mod, "get_node", pause_while_materializing)
    monkeypatch.setattr(api_mod._graph, "delete_edge", record_edge_sync)

    def update_execution():
        conn = get_connection(api_mod.DB_PATH)
        try:
            update_result["value"] = api_mod.update_print_execution(
                conn,
                print_["id"],
                PrintExecutionUpdate(
                    gcode_file_id=replacement_gcode["id"],
                    meta={"result": "partial"},
                ),
            )
        except Exception as exc:
            update_errors.append(exc)
        finally:
            conn.close()

    def delete_execution_edge():
        conn = get_connection(api_mod.DB_PATH)
        try:
            deletion_attempted.set()
            api_mod.delete_edge(conn, replacement_edge_id)
        finally:
            conn.close()
            deletion_complete.set()

    update_thread = threading.Thread(target=update_execution)
    delete_thread = threading.Thread(target=delete_execution_edge)
    update_thread.start()
    assert materializing_response.wait(timeout=5)

    delete_thread.start()
    try:
        assert deletion_attempted.wait(timeout=5)
        assert not deletion_sync_started.wait(timeout=0.2)
    finally:
        allow_response_materialization.set()

    update_thread.join(timeout=5)
    delete_thread.join(timeout=5)
    assert not update_thread.is_alive()
    assert not delete_thread.is_alive()
    assert not update_errors
    assert update_result["value"].printed_as_edge.id == replacement_edge_id
    assert deletion_complete.is_set()
    _assert_graph_matches_database(api_mod.DB_PATH)


def test_concurrent_execution_updates_leave_graph_in_final_database_state(
    client, monkeypatch
):
    """A second PATCH waits until the first transaction's graph sync completes."""
    original_gcode, replacement_gcode, print_, _ = _create_print_execution_fixture(
        client
    )
    final_gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "final.gcode"}
    ).json()

    import lineage.api as api_mod

    first_transaction_finished = threading.Event()
    allow_first_graph_sync = threading.Event()
    second_attempted = threading.Event()
    second_transaction_started = threading.Event()
    errors = []
    results = {}
    update_calls = []
    original_update = api_mod.db_update_print_execution

    def pause_before_first_graph_sync(conn, print_id, gcode_file_id, *args, **kwargs):
        if gcode_file_id == final_gcode["id"]:
            second_transaction_started.set()
        result = original_update(conn, print_id, gcode_file_id, *args, **kwargs)
        update_calls.append(gcode_file_id)
        if gcode_file_id == replacement_gcode["id"]:
            first_transaction_finished.set()
            assert allow_first_graph_sync.wait(timeout=5)
        return result

    monkeypatch.setattr(
        api_mod, "db_update_print_execution", pause_before_first_graph_sync
    )

    def update_execution(name, gcode_file_id, attempted=None):
        conn = get_connection(api_mod.DB_PATH)
        try:
            if attempted is not None:
                attempted.set()
            results[name] = api_mod.update_print_execution(
                conn,
                print_["id"],
                PrintExecutionUpdate(
                    gcode_file_id=gcode_file_id,
                    meta={"result": "partial"},
                ),
            )
        except Exception as exc:
            errors.append(exc)
        finally:
            conn.close()

    first_thread = threading.Thread(
        target=update_execution, args=("first", replacement_gcode["id"])
    )
    second_thread = threading.Thread(
        target=update_execution,
        args=("second", final_gcode["id"], second_attempted),
    )
    first_thread.start()
    assert first_transaction_finished.wait(timeout=5)

    second_thread.start()
    try:
        assert second_attempted.wait(timeout=5)
        assert not second_transaction_started.wait(timeout=0.2)
        assert update_calls == [replacement_gcode["id"]]
    finally:
        allow_first_graph_sync.set()

    first_thread.join(timeout=5)
    second_thread.join(timeout=5)
    assert not first_thread.is_alive()
    assert not second_thread.is_alive()
    assert not errors
    assert results["first"].printed_as_edge.from_id == replacement_gcode["id"]
    assert results["second"].printed_as_edge.from_id == final_gcode["id"]
    assert update_calls == [replacement_gcode["id"], final_gcode["id"]]
    _assert_graph_matches_database(api_mod.DB_PATH)


@pytest.mark.parametrize("invalid_value", ["first", True, 0, -1])
def test_planning_edges_enforce_cardinality_and_sequence(client, invalid_value):
    project, part, board, gcode = _create_planning_fixture(client)
    assert (
        client.post(
            "/edges",
            json={
                "from_id": part["id"],
                "to_id": project["id"],
                "edge_type": "REALIZED_BY",
            },
        ).status_code
        == 201
    )
    invalid_sequence = client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": board["id"],
            "edge_type": "REQUIRES_BOARD",
            "props": {"sequence": invalid_value},
        },
    )
    assert invalid_sequence.status_code == 422

    assert (
        client.post(
            "/edges",
            json={
                "from_id": part["id"],
                "to_id": board["id"],
                "edge_type": "REQUIRES_BOARD",
                "props": {"sequence": 1},
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/edges",
            json={
                "from_id": board["id"],
                "to_id": gcode["id"],
                "edge_type": "TARGETS",
            },
        ).status_code
        == 201
    )
    duplicate_target = client.post(
        "/edges",
        json={
            "from_id": board["id"],
            "to_id": gcode["id"],
            "edge_type": "TARGETS",
        },
    )
    assert duplicate_target.status_code == 409


def test_planned_board_order_swap_is_atomic(client):
    project, part, first_board, first_gcode = _create_planning_fixture(client)
    second_board = client.post(
        "/nodes", json={"type": "PlannedBoard", "label": "lid-b.3mf"}
    ).json()
    second_gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "lid-b.gcode"}
    ).json()
    for from_id, to_id, edge_type, props in (
        (part["id"], project["id"], "REALIZED_BY", {}),
        (part["id"], first_board["id"], "REQUIRES_BOARD", {"sequence": 1}),
        (part["id"], second_board["id"], "REQUIRES_BOARD", {"sequence": 2}),
        (first_board["id"], first_gcode["id"], "TARGETS", {}),
        (second_board["id"], second_gcode["id"], "TARGETS", {}),
    ):
        assert (
            client.post(
                "/edges",
                json={
                    "from_id": from_id,
                    "to_id": to_id,
                    "edge_type": edge_type,
                    "props": props,
                },
            ).status_code
            == 201
        )

    response = client.patch(
        f"/build-parts/{part['id']}/board-order",
        json={
            "board_id": first_board["id"],
            "adjacent_board_id": second_board["id"],
        },
    )
    assert response.status_code == 200
    sequences = {edge["to_id"]: edge["props"]["sequence"] for edge in response.json()}
    assert sequences == {first_board["id"]: 2, second_board["id"]: 1}


def test_planned_board_order_swap_404s_when_board_not_owned_by_part(client):
    """Swapping with a board id that isn't owned by the given BuildPart
    (e.g. belongs to a different part, or doesn't exist) is rejected."""
    project, part, first_board, gcode = _create_planning_fixture(client)
    other_part = client.post(
        "/nodes", json={"type": "BuildPart", "label": "Other Part"}
    ).json()
    unrelated_board = client.post(
        "/nodes", json={"type": "PlannedBoard", "label": "unrelated.gcode"}
    ).json()

    client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": first_board["id"],
            "edge_type": "REQUIRES_BOARD",
            "props": {"sequence": 1},
        },
    )
    client.post(
        "/edges",
        json={
            "from_id": other_part["id"],
            "to_id": unrelated_board["id"],
            "edge_type": "REQUIRES_BOARD",
            "props": {"sequence": 1},
        },
    )

    response = client.patch(
        f"/build-parts/{part['id']}/board-order",
        json={
            "board_id": first_board["id"],
            "adjacent_board_id": unrelated_board["id"],
        },
    )
    assert response.status_code == 404
    assert "not owned by this BuildPart" in response.json()["detail"]


def test_create_build_part_atomically_persists_and_syncs_graph(client):
    project = client.post(
        "/nodes", json={"type": "Project", "label": "Hydro Tower"}
    ).json()

    response = client.post(
        f"/projects/{project['id']}/build-parts",
        json={
            "label": "Lid",
            "meta": {"description": "Upper shell", "notes": "Print twice"},
            "tags": ["shell"],
        },
    )
    assert response.status_code == 201
    body = response.json()
    part = body["part"]
    edge = body["realized_by_edge"]
    assert part["type"] == "BuildPart"
    assert part["label"] == "Lid"
    assert part["meta"]["description"] == "Upper shell"
    assert edge["from_id"] == part["id"]
    assert edge["to_id"] == project["id"]
    assert edge["edge_type"] == "REALIZED_BY"

    assert client.get(f"/nodes/{part['id']}").json() == part
    assert client.get(f"/edges?from_id={part['id']}").json() == [edge]

    import lineage.api as api_mod

    assert api_mod._graph._g.nodes[part["id"]]["type"] == "BuildPart"
    graph_edge = api_mod._graph._g[part["id"]][project["id"]]
    assert graph_edge["id"] == edge["id"]
    assert graph_edge["edge_type"] == "REALIZED_BY"


def test_create_build_part_rejects_invalid_project_or_metadata_without_writes(client):
    not_project = client.post(
        "/nodes", json={"type": "CADFile", "label": "part.step"}
    ).json()

    for project_id, detail in (
        ("missing-project", "Project not found"),
        (not_project["id"], "Not a Project node"),
    ):
        response = client.post(
            f"/projects/{project_id}/build-parts",
            json={"label": "Lid"},
        )
        assert response.status_code == 404
        assert detail in response.json()["detail"]

    invalid_meta = client.post(
        f"/projects/{not_project['id']}/build-parts",
        json={"label": "Lid", "meta": {"description": ["not", "text"]}},
    )
    assert invalid_meta.status_code == 404

    project = client.post(
        "/nodes", json={"type": "Project", "label": "Hydro Tower"}
    ).json()
    invalid_meta = client.post(
        f"/projects/{project['id']}/build-parts",
        json={"label": "Lid", "meta": {"description": ["not", "text"]}},
    )
    assert invalid_meta.status_code == 422
    assert client.get("/nodes?type=BuildPart").json() == []

    import lineage.api as api_mod

    assert all(
        data["type"] != "BuildPart" for _, data in api_mod._graph._g.nodes(data=True)
    )


def test_create_planned_board_atomically_persists_and_syncs_graph(client):
    part = client.post("/nodes", json={"type": "BuildPart", "label": "Lid"}).json()
    sliced = client.post(
        "/nodes", json={"type": "SlicedFile", "label": "lid-a.3mf"}
    ).json()
    gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "lid-a.gcode"}
    ).json()
    assert (
        client.post(
            "/edges",
            json={
                "from_id": part["id"],
                "to_id": sliced["id"],
                "edge_type": "REFERENCES",
            },
        ).status_code
        == 201
    )

    response = client.post(
        f"/build-parts/{part['id']}/planned-boards",
        json={
            "target_gcode_file_id": gcode["id"],
            "sequence": 1,
            "label": "Lid board A",
            "meta": {"notes": "Use textured plate"},
        },
    )
    assert response.status_code == 201
    body = response.json()
    board = body["board"]
    requires_edge = body["requires_board_edge"]
    targets_edge = body["targets_edge"]
    exported_to_edge = body["exported_to_edge"]
    assert board["type"] == "PlannedBoard"
    assert requires_edge["from_id"] == part["id"]
    assert requires_edge["to_id"] == board["id"]
    assert requires_edge["props"]["sequence"] == 1
    assert targets_edge["from_id"] == board["id"]
    assert targets_edge["to_id"] == gcode["id"]
    assert exported_to_edge["from_id"] == sliced["id"]
    assert exported_to_edge["to_id"] == gcode["id"]

    assert client.get(f"/nodes/{board['id']}").json() == board
    assert {
        edge["id"] for edge in client.get(f"/edges?from_id={board['id']}").json()
    } == {targets_edge["id"]}
    assert requires_edge["id"] in {
        edge["id"] for edge in client.get(f"/edges?from_id={part['id']}").json()
    }

    import lineage.api as api_mod

    assert api_mod._graph._g.nodes[board["id"]]["type"] == "PlannedBoard"
    assert api_mod._graph._g[part["id"]][board["id"]]["id"] == requires_edge["id"]
    assert api_mod._graph._g[board["id"]][gcode["id"]]["id"] == targets_edge["id"]
    assert api_mod._graph._g[sliced["id"]][gcode["id"]]["id"] == exported_to_edge["id"]


def test_create_planned_board_rejects_invalid_nodes_without_partial_writes(client):
    part = client.post("/nodes", json={"type": "BuildPart", "label": "Lid"}).json()
    wrong_type = client.post(
        "/nodes", json={"type": "CADFile", "label": "lid-a.step"}
    ).json()
    gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "lid-a.gcode"}
    ).json()

    cases = (
        ("missing-part", gcode["id"], 404),
        (wrong_type["id"], gcode["id"], 404),
        (part["id"], "missing-gcode-file", 422),
        (part["id"], wrong_type["id"], 422),
    )
    for part_id, target_id, status_code in cases:
        response = client.post(
            f"/build-parts/{part_id}/planned-boards",
            json={
                "target_gcode_file_id": target_id,
                "sequence": 1,
                "label": "Lid board A",
            },
        )
        assert response.status_code == status_code

    assert client.get("/nodes?type=PlannedBoard").json() == []
    assert client.get(f"/edges?from_id={part['id']}").json() == []

    import lineage.api as api_mod

    assert all(
        data["type"] != "PlannedBoard" for _, data in api_mod._graph._g.nodes(data=True)
    )


def test_create_planned_board_rejects_duplicate_sequence_without_partial_writes(client):
    part = client.post("/nodes", json={"type": "BuildPart", "label": "Lid"}).json()
    sliced = client.post(
        "/nodes", json={"type": "SlicedFile", "label": "lid-a.3mf"}
    ).json()
    gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "lid-a.gcode"}
    ).json()
    assert (
        client.post(
            "/edges",
            json={
                "from_id": part["id"],
                "to_id": sliced["id"],
                "edge_type": "REFERENCES",
            },
        ).status_code
        == 201
    )
    request = {
        "target_gcode_file_id": gcode["id"],
        "sequence": 1,
        "label": "Lid board",
    }
    first = client.post(
        f"/build-parts/{part['id']}/planned-boards", json=request
    ).json()
    duplicate = client.post(
        f"/build-parts/{part['id']}/planned-boards",
        json={**request, "label": "Duplicate board"},
    )
    assert duplicate.status_code == 409
    assert "already has a board at this sequence" in duplicate.json()["detail"]

    boards = client.get("/nodes?type=PlannedBoard").json()
    assert [board["id"] for board in boards] == [first["board"]["id"]]
    edges = client.get(f"/edges?from_id={part['id']}").json()
    assert [edge["id"] for edge in edges if edge["edge_type"] == "REQUIRES_BOARD"] == [
        first["requires_board_edge"]["id"]
    ]

    import lineage.api as api_mod

    graph_boards = [
        node_id
        for node_id, data in api_mod._graph._g.nodes(data=True)
        if data["type"] == "PlannedBoard"
    ]
    assert graph_boards == [first["board"]["id"]]


@pytest.mark.parametrize("invalid_sequence", ["1", True, 0, -1])
def test_create_planned_board_requires_positive_integer_sequence(
    client, invalid_sequence
):
    part = client.post("/nodes", json={"type": "BuildPart", "label": "Lid"}).json()
    gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "lid-a.gcode"}
    ).json()
    response = client.post(
        f"/build-parts/{part['id']}/planned-boards",
        json={
            "target_gcode_file_id": gcode["id"],
            "sequence": invalid_sequence,
            "label": "lid-a.gcode",
        },
    )
    assert response.status_code == 422
    assert client.get("/nodes?type=PlannedBoard").json() == []

    import lineage.api as api_mod

    assert all(
        data["type"] != "PlannedBoard" for _, data in api_mod._graph._g.nodes(data=True)
    )


def test_planned_print_requires_matching_gcode_file_target(client):
    _, part, board, target_gcode = _create_planning_fixture(client)
    other_gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "other.gcode"}
    ).json()
    print_ = client.post("/nodes", json={"type": "Print", "label": "Attempt"}).json()
    assert (
        client.post(
            "/edges",
            json={
                "from_id": part["id"],
                "to_id": board["id"],
                "edge_type": "REQUIRES_BOARD",
                "props": {"sequence": 1},
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/edges",
            json={
                "from_id": board["id"],
                "to_id": target_gcode["id"],
                "edge_type": "TARGETS",
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/edges",
            json={
                "from_id": other_gcode["id"],
                "to_id": print_["id"],
                "edge_type": "PRINTED_AS",
            },
        ).status_code
        == 201
    )
    response = client.post(
        "/edges",
        json={
            "from_id": print_["id"],
            "to_id": board["id"],
            "edge_type": "SATISFIES_PLAN",
        },
    )
    assert response.status_code == 409


def test_successful_planned_print_requires_a_printed_as_gcode_file(client):
    _, part, board, target_gcode = _create_planning_fixture(client)
    print_ = client.post(
        "/nodes",
        json={"type": "Print", "label": "Attempt", "meta": {"result": "success"}},
    ).json()
    for from_id, to_id, edge_type, props in (
        (part["id"], board["id"], "REQUIRES_BOARD", {"sequence": 1}),
        (board["id"], target_gcode["id"], "TARGETS", {}),
    ):
        assert (
            client.post(
                "/edges",
                json={
                    "from_id": from_id,
                    "to_id": to_id,
                    "edge_type": edge_type,
                    "props": props,
                },
            ).status_code
            == 201
        )

    response = client.post(
        "/edges",
        json={
            "from_id": print_["id"],
            "to_id": board["id"],
            "edge_type": "SATISFIES_PLAN",
        },
    )
    assert response.status_code == 409
    assert "Successful planned Print has no GCodeFile" in response.json()["detail"]


def test_planned_print_cannot_be_updated_to_success_with_wrong_gcode_file(client):
    _, part, board, target_gcode = _create_planning_fixture(client)
    other_gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "other.gcode"}
    ).json()
    print_ = client.post(
        "/nodes",
        json={"type": "Print", "label": "Attempt", "meta": {"result": "fail"}},
    ).json()
    for from_id, to_id, edge_type, props in (
        (part["id"], board["id"], "REQUIRES_BOARD", {"sequence": 1}),
        (board["id"], target_gcode["id"], "TARGETS", {}),
        (other_gcode["id"], print_["id"], "PRINTED_AS", {}),
        (print_["id"], board["id"], "SATISFIES_PLAN", {}),
    ):
        assert (
            client.post(
                "/edges",
                json={
                    "from_id": from_id,
                    "to_id": to_id,
                    "edge_type": edge_type,
                    "props": props,
                },
            ).status_code
            == 201
        )

    response = client.patch(
        f"/nodes/{print_['id']}",
        json={"meta": {"result": "success"}},
    )
    assert response.status_code == 409
    assert "does not match PlannedBoard target" in response.json()["detail"]


def test_project_delete_requires_override_and_cascades_build_plan(client):
    project, part, board, _ = _create_planning_fixture(client)
    assert (
        client.post(
            "/edges",
            json={
                "from_id": part["id"],
                "to_id": project["id"],
                "edge_type": "REALIZED_BY",
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/edges",
            json={
                "from_id": part["id"],
                "to_id": board["id"],
                "edge_type": "REQUIRES_BOARD",
                "props": {"sequence": 1},
            },
        ).status_code
        == 201
    )
    assert client.delete(f"/nodes/{project['id']}").status_code == 409
    assert (
        client.delete(f"/nodes/{project['id']}?cascade_build_plan=true").status_code
        == 204
    )
    assert client.get(f"/nodes/{project['id']}").status_code == 404
    assert client.get(f"/nodes/{part['id']}").status_code == 404
    assert client.get(f"/nodes/{board['id']}").status_code == 404


def test_realized_by_conflict_when_build_part_already_owned(client):
    project_a, part, _, _ = _create_planning_fixture(client)
    project_b = client.post(
        "/nodes", json={"type": "Project", "label": "Other Tower"}
    ).json()
    assert (
        client.post(
            "/edges",
            json={
                "from_id": part["id"],
                "to_id": project_a["id"],
                "edge_type": "REALIZED_BY",
            },
        ).status_code
        == 201
    )
    duplicate = client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": project_b["id"],
            "edge_type": "REALIZED_BY",
        },
    )
    assert duplicate.status_code == 409
    assert "BuildPart already belongs to a Project" in duplicate.json()["detail"]


def test_requires_board_conflict_when_board_already_owned(client):
    _, part_a, board, _ = _create_planning_fixture(client)
    part_b = client.post("/nodes", json={"type": "BuildPart", "label": "Base"}).json()
    assert (
        client.post(
            "/edges",
            json={
                "from_id": part_a["id"],
                "to_id": board["id"],
                "edge_type": "REQUIRES_BOARD",
                "props": {"sequence": 1},
            },
        ).status_code
        == 201
    )
    duplicate = client.post(
        "/edges",
        json={
            "from_id": part_b["id"],
            "to_id": board["id"],
            "edge_type": "REQUIRES_BOARD",
            "props": {"sequence": 1},
        },
    )
    assert duplicate.status_code == 409
    assert "PlannedBoard already belongs to a BuildPart" in duplicate.json()["detail"]


def test_requires_board_conflict_on_duplicate_sequence(client):
    _, part, board_a, _ = _create_planning_fixture(client)
    board_b = client.post(
        "/nodes", json={"type": "PlannedBoard", "label": "lid-b.gcode"}
    ).json()
    assert (
        client.post(
            "/edges",
            json={
                "from_id": part["id"],
                "to_id": board_a["id"],
                "edge_type": "REQUIRES_BOARD",
                "props": {"sequence": 1},
            },
        ).status_code
        == 201
    )
    duplicate = client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": board_b["id"],
            "edge_type": "REQUIRES_BOARD",
            "props": {"sequence": 1},
        },
    )
    assert duplicate.status_code == 409
    assert (
        "BuildPart already has a board at this sequence" in duplicate.json()["detail"]
    )


def test_references_conflict_on_duplicate_sliced_file(client):
    _, part, _, _ = _create_planning_fixture(client)
    sliced = client.post(
        "/nodes", json={"type": "SlicedFile", "label": "lid-a.3mf"}
    ).json()
    assert (
        client.post(
            "/edges",
            json={
                "from_id": part["id"],
                "to_id": sliced["id"],
                "edge_type": "REFERENCES",
            },
        ).status_code
        == 201
    )
    duplicate = client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": sliced["id"],
            "edge_type": "REFERENCES",
        },
    )
    assert duplicate.status_code == 409
    assert "BuildPart already references this SlicedFile" in duplicate.json()["detail"]


def test_legacy_project_source_link_reference_remains_supported(client):
    project = client.post(
        "/nodes", json={"type": "Project", "label": "Hydro Tower"}
    ).json()
    source = client.post(
        "/nodes",
        json={"type": "SourceLink", "label": "Original design"},
    ).json()
    response = client.post(
        "/edges",
        json={
            "from_id": project["id"],
            "to_id": source["id"],
            "edge_type": "REFERENCES",
        },
    )
    assert response.status_code == 201


def test_satisfies_plan_conflict_when_print_already_linked(client):
    _, part, board_a, _ = _create_planning_fixture(client)
    board_b = client.post(
        "/nodes", json={"type": "PlannedBoard", "label": "lid-b.gcode"}
    ).json()
    print_ = client.post(
        "/nodes",
        json={"type": "Print", "label": "Print #1", "meta": {"result": "fail"}},
    ).json()
    for from_id, to_id, edge_type, props in (
        (part["id"], board_a["id"], "REQUIRES_BOARD", {"sequence": 1}),
        (part["id"], board_b["id"], "REQUIRES_BOARD", {"sequence": 2}),
    ):
        assert (
            client.post(
                "/edges",
                json={
                    "from_id": from_id,
                    "to_id": to_id,
                    "edge_type": edge_type,
                    "props": props,
                },
            ).status_code
            == 201
        )
    assert (
        client.post(
            "/edges",
            json={
                "from_id": print_["id"],
                "to_id": board_a["id"],
                "edge_type": "SATISFIES_PLAN",
            },
        ).status_code
        == 201
    )
    duplicate = client.post(
        "/edges",
        json={
            "from_id": print_["id"],
            "to_id": board_b["id"],
            "edge_type": "SATISFIES_PLAN",
        },
    )
    assert duplicate.status_code == 409
    assert "Print already satisfies a PlannedBoard" in duplicate.json()["detail"]


@pytest.mark.parametrize("result", ["fail", "partial"])
def test_nonsuccessful_planned_print_records_different_actual_gcode(client, result):
    """Failed and partial planned attempts may record their actual GCode."""
    project, part, board, target_gcode = _create_planning_fixture(client)
    other_gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "other.gcode"}
    ).json()
    print_ = client.post(
        "/nodes",
        json={"type": "Print", "label": "Attempt", "meta": {"result": result}},
    ).json()
    for from_id, to_id, edge_type, props in (
        (part["id"], project["id"], "REALIZED_BY", {}),
        (part["id"], board["id"], "REQUIRES_BOARD", {"sequence": 1}),
        (board["id"], target_gcode["id"], "TARGETS", {}),
        (print_["id"], board["id"], "SATISFIES_PLAN", {}),
    ):
        assert (
            client.post(
                "/edges",
                json={
                    "from_id": from_id,
                    "to_id": to_id,
                    "edge_type": edge_type,
                    "props": props,
                },
            ).status_code
            == 201
        )

    response = client.post(
        "/edges",
        json={
            "from_id": other_gcode["id"],
            "to_id": print_["id"],
            "edge_type": "PRINTED_AS",
        },
    )
    assert response.status_code == 201
    assert response.json()["from_id"] == other_gcode["id"]

    summary = client.get(f"/projects/{project['id']}/build-plan").json()
    board_summary = summary["parts"][0]["boards"][0]
    assert board_summary["completed"] is False
    assert board_summary["successful_print_id"] is None
    assert summary["complete_boards"] == 0


def test_successful_planned_print_rejects_different_actual_gcode(client):
    """When SATISFIES_PLAN already links a Print to a PlannedBoard with a
    TARGETS GCodeFile, a subsequent PRINTED_AS edge from a *different*
    GCodeFile
    must be rejected (the reverse ordering of
    test_planned_print_requires_matching_gcode_file_target).
    """
    _, part, board, target_gcode = _create_planning_fixture(client)
    other_gcode = client.post(
        "/nodes", json={"type": "GCodeFile", "label": "other.gcode"}
    ).json()
    print_ = client.post(
        "/nodes",
        json={"type": "Print", "label": "Attempt", "meta": {"result": "success"}},
    ).json()
    assert (
        client.post(
            "/edges",
            json={
                "from_id": part["id"],
                "to_id": board["id"],
                "edge_type": "REQUIRES_BOARD",
                "props": {"sequence": 1},
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/edges",
            json={
                "from_id": board["id"],
                "to_id": target_gcode["id"],
                "edge_type": "TARGETS",
            },
        ).status_code
        == 201
    )
    matching_execution = client.post(
        "/edges",
        json={
            "from_id": target_gcode["id"],
            "to_id": print_["id"],
            "edge_type": "PRINTED_AS",
        },
    )
    assert matching_execution.status_code == 201
    assert (
        client.post(
            "/edges",
            json={
                "from_id": print_["id"],
                "to_id": board["id"],
                "edge_type": "SATISFIES_PLAN",
            },
        ).status_code
        == 201
    )
    assert client.delete(f"/edges/{matching_execution.json()['id']}").status_code == 204
    response = client.post(
        "/edges",
        json={
            "from_id": other_gcode["id"],
            "to_id": print_["id"],
            "edge_type": "PRINTED_AS",
        },
    )
    assert response.status_code == 409
    assert (
        "Print is linked to a different PlannedBoard GCode target"
        in response.json()["detail"]
    )


def test_successful_planned_print_matches_target_gcode_file(client):
    """A successful Print can satisfy a plan only after it records an
    execution edge from the exact GCodeFile the PlannedBoard targets."""
    project, part, board, target_gcode = _create_planning_fixture(client)
    print_ = client.post(
        "/nodes",
        json={"type": "Print", "label": "Attempt", "meta": {"result": "success"}},
    ).json()
    assert (
        client.post(
            "/edges",
            json={
                "from_id": part["id"],
                "to_id": project["id"],
                "edge_type": "REALIZED_BY",
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/edges",
            json={
                "from_id": part["id"],
                "to_id": board["id"],
                "edge_type": "REQUIRES_BOARD",
                "props": {"sequence": 1},
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/edges",
            json={
                "from_id": board["id"],
                "to_id": target_gcode["id"],
                "edge_type": "TARGETS",
            },
        ).status_code
        == 201
    )
    response = client.post(
        "/edges",
        json={
            "from_id": target_gcode["id"],
            "to_id": print_["id"],
            "edge_type": "PRINTED_AS",
        },
    )
    assert response.status_code == 201
    assert (
        client.post(
            "/edges",
            json={
                "from_id": print_["id"],
                "to_id": board["id"],
                "edge_type": "SATISFIES_PLAN",
            },
        ).status_code
        == 201
    )
    summary = client.get(f"/projects/{project['id']}/build-plan")
    assert summary.status_code == 200
    assert summary.json()["complete_boards"] == 1


def test_validate_planning_edge_rejects_wrong_node_type(client):
    project, part, board, gcode = _create_planning_fixture(client)
    response = client.post(
        "/edges",
        json={
            "from_id": project["id"],
            "to_id": project["id"],
            "edge_type": "REALIZED_BY",
        },
    )
    assert response.status_code == 422
    assert "Expected BuildPart node" in response.json()["detail"]

    response = client.post(
        "/edges",
        json={
            "from_id": part["id"],
            "to_id": part["id"],
            "edge_type": "REALIZED_BY",
        },
    )
    assert response.status_code == 422
    assert "Expected Project node" in response.json()["detail"]


# ---------------------------------------------------------------------------
# _validate_meta direct unit test
# ---------------------------------------------------------------------------


def test_validate_meta_passes_through_unmapped_node_type():
    """`_validate_meta` is a private helper reused for both create and
    update; if it's ever called with a node type that has no entry in
    NODE_META_SCHEMAS, the meta dict must be returned as-is rather than
    raising."""
    import lineage.api as api_mod

    meta = {"anything": "goes"}
    assert api_mod._validate_meta("NotARealNodeType", meta) == meta


# ---------------------------------------------------------------------------
# Lifespan agent initialization failure
# ---------------------------------------------------------------------------


def test_lifespan_agent_init_failure_is_caught_and_logged(
    tmp_path, monkeypatch, caplog
):
    """If AGENT_PROVIDER is set but constructing the agent raises (bad
    credentials, unreachable provider, etc.), startup must not crash the
    app — it should log a warning and leave /agent/chat disabled rather than
    propagating the exception."""
    import logging

    import lineage.api as api_mod

    db_path = str(tmp_path / "test.db")
    monkeypatch.setenv("LINEAGE_DB", db_path)
    monkeypatch.setenv("AGENT_PROVIDER", "openai")

    def _boom(*_args, **_kwargs):
        raise RuntimeError("provider unavailable")

    monkeypatch.setattr(api_mod, "create_agent", _boom)
    api_mod.DB_PATH = db_path
    api_mod._agent = None

    with caplog.at_level(logging.WARNING, logger="lineage.api"):
        with TestClient(app, raise_server_exceptions=True) as c:
            resp = c.post("/agent/chat", json={"message": "hi"})

    assert resp.status_code == 503
    warning_messages = [
        r.message for r in caplog.records if r.levelno == logging.WARNING
    ]
    assert any("Agent init failed" in m for m in warning_messages)
    assert c.get("/projects").status_code == 200


def test_lifespan_ontology_validation_failure_disables_agent(
    tmp_path, monkeypatch, caplog
):
    """A failed semantic restart clears a stale agent without disabling the API."""
    import logging

    import lineage.api as api_mod

    db_path = str(tmp_path / "test.db")
    monkeypatch.setenv("LINEAGE_DB", db_path)
    monkeypatch.setenv("AGENT_PROVIDER", "openai")
    monkeypatch.setattr(
        api_mod,
        "load_ontology",
        lambda: (_ for _ in ()).throw(RuntimeError("invalid ontology")),
    )
    api_mod.DB_PATH = db_path
    api_mod._agent = object()

    with caplog.at_level(logging.WARNING, logger="lineage.api"):
        with TestClient(app, raise_server_exceptions=True) as c:
            response = c.get("/nodes")
            chat_response = c.post("/agent/chat", json={"message": "hi"})
            assert api_mod._agent is None

    assert response.status_code == 200
    assert chat_response.status_code == 503
    assert api_mod._agent is None
    assert any("Agent init failed" in record.message for record in caplog.records)


@pytest.fixture
def lifespan_mocks(tmp_path, monkeypatch):
    """Provide isolated mocked lifespan dependencies."""
    import lineage.api as api_mod

    db_path = str(tmp_path / "lifespan.db")
    lock_handle = MagicMock()
    lock_handle.fileno.return_value = 123
    conn = MagicMock()
    graph = MagicMock()

    monkeypatch.setattr(api_mod, "DB_PATH", db_path)
    monkeypatch.setattr(api_mod, "_conn", None)
    monkeypatch.setattr(api_mod, "_app_lock_handle", None)
    monkeypatch.setattr(api_mod, "_graph", graph)
    monkeypatch.setattr(api_mod.Path, "open", lambda _path, _mode: lock_handle)
    monkeypatch.setattr(api_mod, "get_connection", lambda _path: conn)
    monkeypatch.setattr(api_mod, "init_db", MagicMock())
    flock = MagicMock()
    monkeypatch.setattr(api_mod.fcntl, "flock", flock)

    return api_mod, conn, flock, graph, lock_handle


def _run_lifespan_with_error(error=None):
    import lineage.api as api_mod

    async def run():
        async with api_mod.lifespan(app):
            if error is not None:
                raise error

    asyncio.run(run())


def test_lifespan_closes_lock_handle_when_lock_is_held(lifespan_mocks):
    api_mod, conn, flock, _graph, lock_handle = lifespan_mocks
    flock.side_effect = BlockingIOError()

    with pytest.raises(RuntimeError, match="Database lock is already held"):
        _run_lifespan_with_error()

    conn.close.assert_not_called()
    assert flock.call_args_list == [
        call(123, api_mod.fcntl.LOCK_EX | api_mod.fcntl.LOCK_NB),
    ]
    lock_handle.close.assert_called_once_with()
    assert api_mod._conn is None
    assert api_mod._app_lock_handle is None


@pytest.mark.parametrize("failure_point", ["init_db", "graph_load"])
def test_lifespan_releases_lock_after_startup_failure(
    lifespan_mocks, monkeypatch, failure_point
):
    api_mod, conn, flock, graph, lock_handle = lifespan_mocks
    startup_error = RuntimeError(f"{failure_point} failed")

    if failure_point == "init_db":
        monkeypatch.setattr(
            api_mod,
            "init_db",
            MagicMock(side_effect=startup_error),
        )
    else:
        graph.load.side_effect = startup_error

    with pytest.raises(RuntimeError) as raised:
        _run_lifespan_with_error()

    assert raised.value is startup_error
    assert conn.close.call_count == 1
    assert flock.call_args_list == [
        call(123, api_mod.fcntl.LOCK_EX | api_mod.fcntl.LOCK_NB),
        call(123, api_mod.fcntl.LOCK_UN),
    ]
    lock_handle.close.assert_called_once_with()
    assert api_mod._conn is None
    assert api_mod._app_lock_handle is None


def test_lifespan_releases_lock_after_cancellation(lifespan_mocks):
    api_mod, conn, flock, _graph, lock_handle = lifespan_mocks
    request_error = asyncio.CancelledError()

    with pytest.raises(asyncio.CancelledError) as raised:
        _run_lifespan_with_error(request_error)

    assert raised.value is request_error
    assert conn.close.call_count == 1
    assert flock.call_args_list == [
        call(123, api_mod.fcntl.LOCK_EX | api_mod.fcntl.LOCK_NB),
        call(123, api_mod.fcntl.LOCK_UN),
    ]
    lock_handle.close.assert_called_once_with()
    assert api_mod._conn is None
    assert api_mod._app_lock_handle is None


def test_lifespan_does_not_mask_startup_error_with_cleanup_error(
    lifespan_mocks, monkeypatch
):
    api_mod, conn, flock, _graph, lock_handle = lifespan_mocks
    startup_error = RuntimeError("database initialization failed")
    conn.close.side_effect = RuntimeError("connection close failed")
    monkeypatch.setattr(api_mod, "init_db", MagicMock(side_effect=startup_error))

    with pytest.raises(RuntimeError) as raised:
        _run_lifespan_with_error()

    assert raised.value is startup_error
    assert conn.close.call_count == 1
    assert flock.call_args_list == [
        call(123, api_mod.fcntl.LOCK_EX | api_mod.fcntl.LOCK_NB),
        call(123, api_mod.fcntl.LOCK_UN),
    ]
    lock_handle.close.assert_called_once_with()


def test_lifespan_releases_lock_when_connection_close_fails(lifespan_mocks):
    api_mod, conn, flock, _graph, lock_handle = lifespan_mocks
    close_error = RuntimeError("connection close failed")
    conn.close.side_effect = close_error

    with pytest.raises(RuntimeError) as raised:
        _run_lifespan_with_error()

    assert raised.value is close_error
    assert conn.close.call_count == 1
    assert flock.call_args_list == [
        call(123, api_mod.fcntl.LOCK_EX | api_mod.fcntl.LOCK_NB),
        call(123, api_mod.fcntl.LOCK_UN),
    ]
    lock_handle.close.assert_called_once_with()
    assert api_mod._conn is None
    assert api_mod._app_lock_handle is None
