"""Live ontology-agent smoke test.

Run only when intentionally configured:
RUN_LIVE_AGENT_TESTS=1 AGENT_PROVIDER=openai|anthropic AGENT_MODEL=<model>
and the matching OPENAI_API_KEY or ANTHROPIC_API_KEY must be set. For example:
RUN_LIVE_AGENT_TESTS=1 AGENT_PROVIDER=openai AGENT_MODEL=gpt-4o OPENAI_API_KEY=...
uv run pytest tests/live/test_ontology_agent_live.py -v --no-cov.

The test constructs the configured provider model directly; it never uses a
fake model or falls back to another provider.
"""

from __future__ import annotations

import json

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from lineage.agent import build_llm, create_agent
from lineage.db import get_connection, init_db
from lineage.graph import LineageGraph
from lineage.ontology_resources import load_ontology
from lineage.semantic_validation import validate_and_generate_semantic_context
from tests.fixtures.seed_ontology_agent_uat import seed_ontology_agent_uat


def _last_ai_answer(result: dict) -> str:
    """Return the final textual AI response from a LangGraph agent result."""
    for message in reversed(result["messages"]):
        if isinstance(message, AIMessage):
            return message.text.strip()
    return ""


@pytest.mark.live_agent
def test_live_agent_routes_completed_board_question_with_evidence(
    tmp_path, live_agent_configuration: tuple[str, str]
) -> None:
    """Ask one bounded fulfillment question against seeded, validated data."""
    provider, model = live_agent_configuration
    db_path = tmp_path / "live-ontology-agent.db"
    conn = get_connection(db_path)
    try:
        init_db(conn)
        ids = seed_ontology_agent_uat(conn)
        graph = LineageGraph()
        graph.load(conn)
        semantic_context = validate_and_generate_semantic_context(load_ontology())
        agent = create_agent(
            str(db_path),
            graph,
            build_llm(provider, model),
            semantic_context=semantic_context,
        )

        result = agent.invoke(
            {
                "messages": [
                    HumanMessage(
                        content=(
                            "For the Project labeled 'Hydro Tower', "
                            "list only completed planned boards. For each, name the "
                            "target G-code, the successful Print that completed it, "
                            "and actual filament only from that Print's USED_SPOOL "
                            "evidence. State when spool evidence is missing."
                        )
                    )
                ]
            }
        )
    finally:
        conn.close()

    assert not result.get("error"), "live agent returned an error result"
    assert _last_ai_answer(result), "live agent returned an empty answer"
    tool_messages = [
        message for message in result["messages"] if isinstance(message, ToolMessage)
    ]
    project_tools = [
        message
        for message in tool_messages
        if message.name == "get_project_execution_status"
    ]
    assert project_tools, "live agent did not route through project execution status"
    payload = json.loads(project_tools[-1].content)
    assert payload["status"] == "ok"
    assert payload["project"]["id"] == ids["hydro_tower_project"]
    assert payload["filtered_boards"] == payload["boards"]
    assert payload["returned_count"] <= payload["limit"]
    assert {item["board"]["id"] for item in payload["completed_boards"]} == {
        ids["base_board"],
        ids["missing_spool_board"],
        ids["multiple_success_board"],
    }
    assert {
        evidence["edge_type"]
        for evidence in payload["evidence"]
        if evidence["kind"] == "instance_edge"
    } >= {"TARGETS", "PRINTED_AS", "SATISFIES_PLAN", "USED_SPOOL"}
