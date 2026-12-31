"""Focused planning tests for SlicedFile-to-GCodeFile provenance."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from lineage.db import get_connection, init_db
from lineage.graph import LineageGraph


@pytest.fixture
def source_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[TestClient]:
    """Run the shared app against an isolated database for planning tests."""
    import lineage.api as api_mod

    db_path = tmp_path / "planning-api.db"
    previous_db_path = api_mod.DB_PATH
    previous_conn = api_mod._conn
    previous_graph = api_mod._graph
    previous_agent = api_mod._agent

    monkeypatch.setenv("LINEAGE_DB", str(db_path))
    monkeypatch.delenv("AGENT_PROVIDER", raising=False)
    api_mod.DB_PATH = str(db_path)
    api_mod._conn = None
    api_mod._graph = LineageGraph()
    conn = get_connection(db_path)
    init_db(conn)
    conn.close()

    try:
        with TestClient(api_mod.app, raise_server_exceptions=False) as client:
            yield client
    finally:
        api_mod.DB_PATH = previous_db_path
        api_mod._conn = previous_conn
        api_mod._graph = previous_graph
        api_mod._agent = previous_agent


def _create_node(client: TestClient, node_type: str, label: str) -> dict:
    response = client.post("/nodes", json={"type": node_type, "label": label})
    assert response.status_code == 201
    return response.json()


def _reference_master(client: TestClient, part_id: str, master_id: str) -> None:
    response = client.post(
        "/edges",
        json={
            "from_id": part_id,
            "to_id": master_id,
            "edge_type": "REFERENCES",
        },
    )
    assert response.status_code == 201


def _create_board(
    client: TestClient,
    part_id: str,
    gcode_id: str,
    *,
    sequence: int = 1,
    master_id: str | None = None,
) -> TestClient:
    body: dict[str, str | int] = {
        "target_gcode_file_id": gcode_id,
        "sequence": sequence,
        "label": f"Board {sequence}",
    }
    if master_id is not None:
        body["source_sliced_file_id"] = master_id
    return client.post(f"/build-parts/{part_id}/planned-boards", json=body)


def _outgoing_edges(client: TestClient, node_id: str, edge_type: str) -> list[dict]:
    return [
        edge
        for edge in client.get(f"/edges?from_id={node_id}").json()
        if edge["edge_type"] == edge_type
    ]


def _incoming_edges(client: TestClient, node_id: str, edge_type: str) -> list[dict]:
    return [
        edge
        for edge in client.get(f"/edges?to_id={node_id}").json()
        if edge["edge_type"] == edge_type
    ]


def test_planned_board_uses_the_sole_referenced_master_automatically(
    source_client: TestClient,
) -> None:
    part = _create_node(source_client, "BuildPart", "Lid")
    master = _create_node(source_client, "SlicedFile", "lid.3mf")
    gcode = _create_node(source_client, "GCodeFile", "lid.gcode")
    _reference_master(source_client, part["id"], master["id"])

    response = _create_board(source_client, part["id"], gcode["id"])

    assert response.status_code == 201
    body = response.json()
    assert body["requires_board_edge"]["from_id"] == part["id"]
    assert body["targets_edge"]["to_id"] == gcode["id"]
    assert body["exported_to_edge"]["from_id"] == master["id"]
    assert body["exported_to_edge"]["to_id"] == gcode["id"]

    import lineage.api as api_mod

    board_id = body["board"]["id"]
    assert api_mod._graph._g.has_edge(part["id"], board_id)
    assert api_mod._graph._g.has_edge(board_id, gcode["id"])
    assert api_mod._graph._g.has_edge(master["id"], gcode["id"])


def test_planned_board_with_multiple_masters_requires_a_selected_reference(
    source_client: TestClient,
) -> None:
    part = _create_node(source_client, "BuildPart", "Lid")
    master_a = _create_node(source_client, "SlicedFile", "lid-a.3mf")
    master_b = _create_node(source_client, "SlicedFile", "lid-b.3mf")
    gcode = _create_node(source_client, "GCodeFile", "lid.gcode")
    _reference_master(source_client, part["id"], master_a["id"])
    _reference_master(source_client, part["id"], master_b["id"])

    unresolved = _create_board(source_client, part["id"], gcode["id"])

    assert unresolved.status_code == 422
    assert "multiple SlicedFile masters" in unresolved.json()["detail"]
    assert source_client.get("/nodes?type=PlannedBoard").json() == []
    assert _outgoing_edges(source_client, master_a["id"], "EXPORTED_TO") == []

    unrelated_master = _create_node(source_client, "SlicedFile", "unrelated.3mf")
    invalid_selection = _create_board(
        source_client,
        part["id"],
        gcode["id"],
        master_id=unrelated_master["id"],
    )
    assert invalid_selection.status_code == 422
    assert "referenced by the BuildPart" in invalid_selection.json()["detail"]

    selected = _create_board(
        source_client,
        part["id"],
        gcode["id"],
        master_id=master_b["id"],
    )

    assert selected.status_code == 201
    assert selected.json()["exported_to_edge"]["from_id"] == master_b["id"]


def test_missing_master_blocks_board_creation_without_partial_writes(
    source_client: TestClient,
) -> None:
    part = _create_node(source_client, "BuildPart", "Lid")
    gcode = _create_node(source_client, "GCodeFile", "lid.gcode")

    response = _create_board(source_client, part["id"], gcode["id"])

    assert response.status_code == 422
    assert "must reference a SlicedFile master" in response.json()["detail"]
    assert source_client.get("/nodes?type=PlannedBoard").json() == []
    assert _outgoing_edges(source_client, part["id"], "REQUIRES_BOARD") == []
    assert _incoming_edges(source_client, gcode["id"], "EXPORTED_TO") == []


def test_planned_board_reuses_an_identical_existing_source_edge(
    source_client: TestClient,
) -> None:
    part = _create_node(source_client, "BuildPart", "Lid")
    master = _create_node(source_client, "SlicedFile", "lid.3mf")
    gcode = _create_node(source_client, "GCodeFile", "lid.gcode")
    _reference_master(source_client, part["id"], master["id"])
    source = source_client.post(
        "/edges",
        json={
            "from_id": master["id"],
            "to_id": gcode["id"],
            "edge_type": "EXPORTED_TO",
        },
    ).json()

    response = _create_board(source_client, part["id"], gcode["id"])

    assert response.status_code == 201
    assert response.json()["exported_to_edge"]["id"] == source["id"]
    assert _outgoing_edges(source_client, master["id"], "EXPORTED_TO") == [source]


def test_planned_board_rejects_a_conflicting_existing_source(
    source_client: TestClient,
) -> None:
    part = _create_node(source_client, "BuildPart", "Lid")
    master = _create_node(source_client, "SlicedFile", "lid.3mf")
    other_master = _create_node(source_client, "SlicedFile", "other.3mf")
    gcode = _create_node(source_client, "GCodeFile", "lid.gcode")
    _reference_master(source_client, part["id"], master["id"])
    source_client.post(
        "/edges",
        json={
            "from_id": other_master["id"],
            "to_id": gcode["id"],
            "edge_type": "EXPORTED_TO",
        },
    )

    response = _create_board(source_client, part["id"], gcode["id"])

    assert response.status_code == 409
    assert "different SlicedFile source" in response.json()["detail"]
    assert source_client.get("/nodes?type=PlannedBoard").json() == []
    assert _outgoing_edges(source_client, master["id"], "EXPORTED_TO") == []


def test_deleting_planned_board_preserves_shared_source_provenance(
    source_client: TestClient,
) -> None:
    part = _create_node(source_client, "BuildPart", "Lid")
    master = _create_node(source_client, "SlicedFile", "lid.3mf")
    gcode = _create_node(source_client, "GCodeFile", "lid.gcode")
    _reference_master(source_client, part["id"], master["id"])
    created = _create_board(source_client, part["id"], gcode["id"]).json()

    deleted = source_client.delete(f"/nodes/{created['board']['id']}")

    assert deleted.status_code == 204
    assert _outgoing_edges(source_client, master["id"], "EXPORTED_TO") == [
        created["exported_to_edge"]
    ]


def test_gcode_print_matching_target_completes_a_planned_board(
    source_client: TestClient,
) -> None:
    project = _create_node(source_client, "Project", "Hydro Tower")
    part = _create_node(source_client, "BuildPart", "Lid")
    master = _create_node(source_client, "SlicedFile", "lid.3mf")
    gcode = _create_node(source_client, "GCodeFile", "lid.gcode")
    print_ = _create_node(source_client, "Print", "Lid attempt")
    assert (
        source_client.post(
            "/edges",
            json={
                "from_id": part["id"],
                "to_id": project["id"],
                "edge_type": "REALIZED_BY",
            },
        ).status_code
        == 201
    )
    _reference_master(source_client, part["id"], master["id"])
    board = _create_board(source_client, part["id"], gcode["id"]).json()["board"]
    assert (
        source_client.post(
            "/edges",
            json={
                "from_id": gcode["id"],
                "to_id": print_["id"],
                "edge_type": "PRINTED_AS",
            },
        ).status_code
        == 201
    )
    assert (
        source_client.post(
            "/edges",
            json={
                "from_id": print_["id"],
                "to_id": board["id"],
                "edge_type": "SATISFIES_PLAN",
            },
        ).status_code
        == 201
    )

    summary = source_client.get(f"/projects/{project['id']}/build-plan")

    assert summary.status_code == 200
    assert summary.json()["complete_boards"] == 1
    assert summary.json()["parts"][0]["boards"][0]["gcode_file_id"] == gcode["id"]
