"""Deterministic acceptance coverage for the approved ontology-agent UAT matrix.

Each ``test_us*`` test maps directly to one row in
``openspec/changes/add-ontology-grounded-agent/user-stories.md``.  It invokes
the approved in-process agent tools against the reusable SQLite UAT seed; no
network, LLM credentials, generated SQL, or generated SPARQL is involved.
"""

from __future__ import annotations

import json
import sqlite3
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, SystemMessage, ToolMessage

from lineage.agent import create_agent
from lineage.api import ChatResponse, app
from lineage.graph import LineageGraph
from lineage.semantic_contract import PlanFulfillmentState
from lineage.semantic_queries import (
    EntityResolutionStatus,
    StructuralAmbiguityError,
    get_board_execution_details,
    get_project_execution_status,
)
from tests.fixtures.seed_ontology_agent_uat import (
    seed_ontology_agent_structural_ambiguity,
    seed_ontology_agent_uat,
)


def _approved_tools(conn: sqlite3.Connection, graph: LineageGraph) -> dict:
    """Expose the actual fixed tools registered by the semantic agent."""
    db_path = conn.execute("PRAGMA database_list").fetchone()[2]
    agent = create_agent(db_path, graph, MagicMock())
    return dict(agent.nodes["tools"].bound._tools_by_name)


def _snapshot(conn: sqlite3.Connection) -> tuple[list[tuple], list[tuple]]:
    return (
        [tuple(row) for row in conn.execute("SELECT * FROM nodes ORDER BY id")],
        [tuple(row) for row in conn.execute("SELECT * FROM edges ORDER BY id")],
    )


def _assert_evidence_shape(payload: dict) -> None:
    assert payload["status"] == "ok"
    assert isinstance(payload["sources"], list)
    assert isinstance(payload["evidence"], list)
    assert all(
        {"kind", "label", "ontology_iri"} <= evidence.keys()
        for evidence in payload["evidence"]
    )
    json.dumps(payload)


@pytest.fixture
def uat(conn, graph):
    ids = seed_ontology_agent_uat(conn)
    graph.load(conn)
    return conn, ids, _approved_tools(conn, graph)


@pytest.fixture
def api_client(monkeypatch, tmp_path):
    """Start the real endpoint with a fixed mock agent and no provider credentials."""
    import lineage.api as api_mod

    original_db_path = api_mod.DB_PATH
    monkeypatch.delenv("AGENT_PROVIDER", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    api_mod.DB_PATH = str(tmp_path / "uat-api.db")
    api_mod._agent = None

    with TestClient(app, raise_server_exceptions=True) as client:
        yield client

    api_mod.DB_PATH = original_db_path
    api_mod._agent = None


def test_us1_planned_board_concept_uses_mapping_only_evidence(uat):
    """US-1: “What is a planned board?” uses describe_concept only."""
    conn, _, tools = uat
    before = _snapshot(conn)

    result = tools["describe_concept"].invoke({"local_term": "PlannedBoard"})

    _assert_evidence_shape(result)
    assert result["sources"] == []
    assert result["runtime_storage"][0]["node_type"] == "PlannedBoard"
    assert result["runtime_storage"][0]["storage_paths"] == ["meta.notes"]
    assert {relationship["local_term"] for relationship in result["relationships"]} >= {
        "requiresBoard",
        "targets",
    }
    assert _snapshot(conn) == before


def test_us2_sliced_to_print_relationship_is_directed_and_mapping_only(uat):
    """US-2: “How does a sliced file become a print?” follows approved links."""
    conn, _, tools = uat
    before = _snapshot(conn)

    result = tools["explain_relationship_path"].invoke(
        {"from_local_term": "SlicedFile", "to_local_term": "Print"}
    )

    _assert_evidence_shape(result)
    assert result["sources"] == []
    assert [
        (segment["local_term"], segment["from_local_term"], segment["to_local_term"])
        for segment in result["segments"]
    ] == [
        ("exportedTo", "SlicedFile", "GCodeFile"),
        ("printedAs", "GCodeFile", "Print"),
    ]
    assert all(segment["classification"] == "lineage" for segment in result["segments"])
    assert _snapshot(conn) == before


def test_us3_successful_egeloo_pla_lookup_returns_only_matching_facts(uat):
    """US-3: successful Egeloo PLA lookup excludes failed and mismatched prints."""
    conn, ids, tools = uat
    before = _snapshot(conn)

    result = tools["find_successful_prints_by_material"].invoke(
        {"material": "PLA", "brand": "Egeloo"}
    )

    _assert_evidence_shape(result)
    assert [print_["id"] for print_ in result["prints"]] == [ids["tower_base_print"]]
    assert [spool["id"] for spool in result["spools"]] == [ids["egeloo_pla_spool"]]
    assert {source["id"] for source in result["sources"]} == {
        ids["tower_base_print"],
        ids["egeloo_pla_spool"],
    }
    assert any(
        evidence["edge_type"] == "USED_SPOOL"
        for evidence in result["evidence"]
        if evidence["kind"] == "instance_edge"
    )
    assert _snapshot(conn) == before


def test_us4_hydro_tower_incomplete_boards_preserve_attempt_evidence(uat):
    """US-4: failed, partial, mismatched, and unstarted boards remain incomplete."""
    conn, ids, tools = uat
    before = _snapshot(conn)

    result = tools["get_project_execution_status"].invoke(
        {"project_id": ids["hydro_tower_project"], "limit": 20}
    )
    by_board = {board["board"]["id"]: board for board in result["boards"]}

    _assert_evidence_shape(result)
    assert by_board[ids["base_board"]]["completed"] is True
    assert (
        by_board[ids["base_board"]]["successful_print"]["id"] == ids["tower_base_print"]
    )
    assert {board["board"]["id"] for board in result["incomplete_boards"]} == {
        ids["failed_board"],
        ids["partial_board"],
        ids["mismatched_board"],
        ids["unstarted_board"],
    }
    assert by_board[ids["failed_board"]]["attempts"][0]["meta"]["result"] == "fail"
    assert by_board[ids["partial_board"]]["attempts"][0]["meta"]["result"] == "partial"
    assert by_board[ids["mismatched_board"]]["attempts"][0]["meta"]["result"] == (
        "success"
    )
    assert by_board[ids["mismatched_board"]]["completed"] is False
    assert by_board[ids["unstarted_board"]]["attempts"] == []
    assert {
        evidence["edge_type"]
        for evidence in result["evidence"]
        if evidence["kind"] == "instance_edge"
    } >= {
        "REALIZED_BY",
        "REQUIRES_BOARD",
        "TARGETS",
        "SATISFIES_PLAN",
        "PRINTED_AS",
    }
    assert _snapshot(conn) == before


def test_fulfillment_query_reports_completed_boards_actual_material_and_evidence(uat):
    """Completed-board facts come from the invariant and USED_SPOOL, not filenames."""
    conn, ids, _ = uat
    before = _snapshot(conn)

    result = get_project_execution_status(conn, ids["hydro_tower_project"])
    by_board = {item.board.id: item for item in result.boards}

    assert result.total_count == 7
    assert result.satisfied_count == result.completed_count == 3
    assert result.attempted_count == 3
    assert result.unstarted_count == 1
    assert result.incomplete_count == 4
    assert {item.board.id for item in result.completed_boards} == {
        ids["base_board"],
        ids["missing_spool_board"],
        ids["multiple_success_board"],
    }

    base = by_board[ids["base_board"]]
    assert base.fulfillment_state == PlanFulfillmentState.satisfied
    assert base.target_gcode.id == ids["tower_base_target"]
    assert base.target_gcode.meta["filament_material"] == "PETG"
    assert base.primary_completing_print.id == ids["tower_base_print"]
    assert [spool.id for spool in base.primary_completing_print_spools] == [
        ids["egeloo_pla_spool"]
    ]
    assert base.primary_completing_print_spools[0].meta["material"] == "PLA"

    missing_spool = by_board[ids["missing_spool_board"]]
    assert missing_spool.completed is True
    assert missing_spool.primary_completing_print_spools == []
    assert missing_spool.missing_segments == ["Print --USED_SPOOL--> FilamentSpool"]

    multiple = by_board[ids["multiple_success_board"]]
    assert [item.id for item in multiple.completing_prints] == [
        ids["multiple_success_print"],
        ids["multiple_success_later_print"],
    ]
    assert multiple.primary_completing_print.id == ids["multiple_success_print"]
    assert [spool.id for spool in multiple.primary_completing_print_spools] == [
        ids["egeloo_petg_spool"]
    ]
    assert ids["other_pla_spool"] not in {source.id for source in result.sources}
    assert {
        evidence.edge_type.value
        for evidence in result.evidence
        if evidence.edge_type is not None
    } >= {"TARGETS", "PRINTED_AS", "SATISFIES_PLAN", "USED_SPOOL"}
    assert _snapshot(conn) == before


def test_board_execution_detail_query_batches_ids_and_scopes_duplicate_labels(uat):
    """Follow-ups retain board IDs and exact labels require Project scope."""
    conn, ids, _ = uat
    before = _snapshot(conn)
    completed_ids = [
        ids["base_board"],
        ids["missing_spool_board"],
        ids["multiple_success_board"],
    ]

    ambiguous = get_board_execution_details(
        conn,
        exact_label="Hydro Tower base board",
    )
    scoped = get_board_execution_details(
        conn,
        exact_label="Hydro Tower base board",
        project_id=ids["hydro_tower_project"],
    )
    batch = get_board_execution_details(
        conn,
        board_ids=completed_ids,
        project_id=ids["hydro_tower_project"],
    )

    assert ambiguous.status == EntityResolutionStatus.disambiguation
    assert {candidate.id for candidate in ambiguous.candidates} == {
        ids["base_board"],
        ids["duplicate_board"],
    }
    assert scoped.status == EntityResolutionStatus.resolved
    assert [item.board.id for item in scoped.boards] == [ids["base_board"]]
    assert batch.status == EntityResolutionStatus.resolved
    assert {item.board.id for item in batch.boards} == set(completed_ids)
    assert all(item.completed for item in batch.boards)
    assert {source.id for source in batch.sources} >= set(completed_ids)
    assert _snapshot(conn) == before


def test_structural_ambiguity_uses_an_isolated_fixture(conn):
    """Ambiguous graph shape fails without contaminating the reusable Project."""
    ids = seed_ontology_agent_structural_ambiguity(conn)
    before = _snapshot(conn)

    with pytest.raises(
        StructuralAmbiguityError,
        match="Ambiguous PlannedBoard TARGETS relationship",
    ):
        get_project_execution_status(conn, ids["project"])

    assert _snapshot(conn) == before


def test_fulfillment_tools_support_the_full_multi_turn_board_flow(uat):
    """Project and batch-board tools preserve stable IDs across follow-ups."""
    conn, ids, tools = uat
    before = _snapshot(conn)

    project_result = tools["get_project_execution_status"].invoke(
        {"project_id": ids["hydro_tower_project"], "limit": 20}
    )
    completed_ids = [item["board"]["id"] for item in project_result["completed_boards"]]
    detail_result = tools["get_board_execution_details"].invoke(
        {
            "board_ids": completed_ids,
            "project_id": ids["hydro_tower_project"],
        }
    )

    _assert_evidence_shape(project_result)
    _assert_evidence_shape(detail_result)
    assert set(completed_ids) == {
        ids["base_board"],
        ids["missing_spool_board"],
        ids["multiple_success_board"],
    }
    assert detail_result["resolution_status"] == EntityResolutionStatus.resolved.value
    assert {item["board"]["id"] for item in detail_result["boards"]} == set(
        completed_ids
    )
    assert all(item["completed"] for item in detail_result["boards"])
    assert all(item["attempts"] for item in detail_result["boards"])
    assert {item["target_gcode"]["id"] for item in detail_result["boards"]} == {
        ids["tower_base_target"],
        ids["missing_spool_target"],
        ids["multiple_success_target"],
    }
    assert {
        item["primary_completing_print"]["id"] for item in detail_result["boards"]
    } == {
        ids["tower_base_print"],
        ids["missing_spool_print"],
        ids["multiple_success_print"],
    }
    assert {source["id"] for source in detail_result["sources"]} >= set(completed_ids)
    assert {
        evidence["edge_type"]
        for evidence in detail_result["evidence"]
        if evidence["kind"] == "instance_edge"
    } >= {"TARGETS", "PRINTED_AS", "SATISFIES_PLAN"}
    assert _snapshot(conn) == before


def test_project_reference_disambiguates_and_execution_payload_stays_bounded(uat):
    """Approximate references disambiguate and exact execution stays bounded."""
    conn, ids, tools = uat
    before = _snapshot(conn)

    ambiguous = tools["get_project_execution_status"].invoke(
        {"project_id": "hydro tower project"}
    )
    result = tools["get_project_execution_status"].invoke(
        {
            "project_id": "Hydro Tower",
            "board_filter": "all",
            "limit": 2,
        }
    )

    assert ambiguous["status"] == "disambiguation"
    assert {candidate["label"] for candidate in ambiguous["candidates"]} == {
        "Hydro Tower",
        "Hydro Tower Archive",
    }
    _assert_evidence_shape(result)
    assert result["project"]["id"] == ids["hydro_tower_project"]
    assert result["total_count"] == result["matched_count"] == 7
    assert result["returned_count"] == 2
    assert result["truncated"] is True
    assert len(result["boards"]) == 2
    assert len(result["filtered_boards"]) == 2
    assert len(json.dumps(result).encode("utf-8")) < 100_000
    assert _snapshot(conn) == before


def test_project_list_history_does_not_poison_followup_identity(api_client):
    """Unrelated source IDs from a Project list are not mapped to reply ordinals."""
    import lineage.api as api_mod

    fake_agent = MagicMock()
    fake_agent.invoke.return_value = {
        "messages": [AIMessage(content="I will resolve HDRY by its label.")]
    }
    api_mod._agent = fake_agent
    history = [
        {"role": "user", "content": "List every Project."},
        {
            "role": "assistant",
            "content": "1. Elegoo Enhance - Raizer\n2. HDRY System 2 level",
            "sources": [
                {
                    "id": "raizer-project",
                    "type": "Project",
                    "label": "Elegoo Enhance - Raizer",
                },
                {
                    "id": "hdry-project",
                    "type": "Project",
                    "label": "HDRY System 2 level",
                },
            ],
            "evidence": [],
        },
    ]

    response = api_client.post(
        "/agent/chat",
        json={
            "message": "How many boards are associated with the HDRY project?",
            "history": history,
        },
    )

    assert response.status_code == 200
    invoked_messages = fake_agent.invoke.call_args.args[0]["messages"]
    assert not any(isinstance(message, SystemMessage) for message in invoked_messages)
    assert invoked_messages[-1].content == (
        "How many boards are associated with the HDRY project?"
    )


def test_fulfillment_multi_turn_endpoint_keeps_reply_scoped_evidence(
    uat,
    api_client,
):
    """The four-turn completion conversation remains grounded at the API boundary."""
    import lineage.api as api_mod

    _, ids, tools = uat
    project_payload = tools["get_project_execution_status"].invoke(
        {"project_id": ids["hydro_tower_project"], "limit": 20}
    )
    completed_ids = [
        item["board"]["id"] for item in project_payload["completed_boards"]
    ]
    details_payload = tools["get_board_execution_details"].invoke(
        {
            "board_ids": completed_ids,
            "project_id": ids["hydro_tower_project"],
        }
    )
    turns = (
        (
            "Which Hydro Tower boards are completed, and what filament did they use?",
            project_payload,
            "Three boards are satisfied; actual material comes from each completing "
            "Print's USED_SPOOL evidence.",
        ),
        (
            "Are those boards completed?",
            details_payload,
            "Yes. Each referenced board is Satisfied by a successful target-matched "
            "Print.",
        ),
        (
            "Do they have Prints associated with them?",
            details_payload,
            "Yes. Each board has linked attempts and a primary completing Print.",
        ),
        (
            "Which target G-code and successful Print completed each one?",
            details_payload,
            "The target G-code and primary completing Print are listed in the "
            "grounded board details.",
        ),
    )
    history: list[dict[str, str]] = []

    for index, (question, payload, reply) in enumerate(turns):
        fake_agent = MagicMock()
        fake_agent.invoke.return_value = {
            "messages": [
                ToolMessage(
                    content=json.dumps(payload),
                    tool_call_id=f"fulfillment-turn-{index}",
                ),
                AIMessage(content=reply),
            ]
        }
        api_mod._agent = fake_agent

        response = api_client.post(
            "/agent/chat",
            json={"message": question, "history": history},
        )

        assert response.status_code == 200
        assert response.json() == {
            "reply": reply,
            "sources": payload["sources"],
            "evidence": payload["evidence"],
        }
        invoked_messages = fake_agent.invoke.call_args.args[0]["messages"]
        assert invoked_messages[-1].content == question
        assert len(invoked_messages) == len(history) + 1
        history.extend(
            (
                {"role": "user", "content": question},
                {"role": "assistant", "content": reply},
            )
        )


def test_us5_tower_base_provenance_is_concrete_source_to_material(uat):
    """US-5: Tower base v1 follows only recorded source-to-material edges."""
    conn, ids, tools = uat
    before = _snapshot(conn)

    result = tools["trace_print_provenance"].invoke(
        {"print_id": ids["tower_base_print"]}
    )

    _assert_evidence_shape(result)
    assert result["missing_segments"] == []
    assert [node["id"] for node in result["nodes"]] == [
        ids["tower_base_print"],
        ids["tower_base_target"],
        ids["tower_sliced"],
        ids["tower_cad"],
        ids["tower_source"],
        ids["egeloo_pla_spool"],
    ]
    assert {
        evidence["edge_type"]
        for evidence in result["evidence"]
        if evidence["kind"] == "instance_edge"
    } == {"SPAWNED", "SLICED_TO", "EXPORTED_TO", "PRINTED_AS", "USED_SPOOL"}
    assert _snapshot(conn) == before


def test_us6_future_terms_return_limits_without_instance_data(uat):
    """US-6: personnel, assembly, and constraints remain explicit future limits."""
    conn, _, tools = uat
    before = _snapshot(conn)

    results = [
        tools["explain_support_limit"].invoke({"local_term": term})
        for term in ("Personnel", "AssembleStep", "Constraint")
    ]

    for result in results:
        _assert_evidence_shape(result)
        assert result["sources"] == []
        assert result["evidence"][0]["kind"] == "capability_limit"
        assert "No corresponding application data is recorded" in result["limitation"]
    assert _snapshot(conn) == before


def test_accepted_tool_payloads_remain_fixed_and_api_compatible(uat, api_client):
    """All six UAT payloads survive mocked agent ToolMessage parsing unchanged."""
    import lineage.api as api_mod

    _, ids, tools = uat
    calls: tuple[tuple[str, dict[str, str]], ...] = (
        ("describe_concept", {"local_term": "PlannedBoard"}),
        (
            "explain_relationship_path",
            {"from_local_term": "SlicedFile", "to_local_term": "Print"},
        ),
        (
            "find_successful_prints_by_material",
            {"material": "PLA", "brand": "Egeloo"},
        ),
        ("get_project_execution_status", {"project_id": ids["hydro_tower_project"]}),
        (
            "get_board_execution_details",
            {
                "board_ids": [ids["base_board"]],
                "project_id": ids["hydro_tower_project"],
            },
        ),
        ("trace_print_provenance", {"print_id": ids["tower_base_print"]}),
        ("explain_support_limit", {"local_term": "Personnel"}),
    )
    fixed_semantic_tools = {name for name, _ in calls}
    assert fixed_semantic_tools <= set(tools)
    assert all("query" not in tools[name].args for name in fixed_semantic_tools)

    for tool_name, arguments in calls:
        payload = tools[tool_name].invoke(arguments)
        _assert_evidence_shape(payload)
        fake_agent = MagicMock()
        fake_agent.invoke.return_value = {
            "messages": [
                ToolMessage(
                    content=json.dumps(payload), tool_call_id=f"uat-{tool_name}"
                ),
                AIMessage(content=f"Grounded {tool_name} result."),
            ]
        }
        api_mod._agent = fake_agent

        response = api_client.post("/agent/chat", json={"message": tool_name})

        assert response.status_code == 200
        body = response.json()
        assert body["reply"] == f"Grounded {tool_name} result."
        assert body["sources"] == payload["sources"]
        assert body["evidence"] == payload["evidence"]

    legacy = ChatResponse(
        reply="Legacy source-only response.",
        sources=[
            {"id": ids["tower_base_print"], "type": "Print", "label": "Tower base v1"}
        ],
    )
    assert legacy.evidence == []
