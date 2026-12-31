"""Shared fixtures for print-lineage tests."""

import os

import pytest

from lineage.db import get_connection, init_db
from lineage.graph import LineageGraph

llm_available = pytest.mark.skipif(
    not os.environ.get("OPENAI_API_KEY") and not os.environ.get("ANTHROPIC_API_KEY"),
    reason="No LLM API key configured",
)

_LIVE_AGENT_PROVIDER_CREDENTIALS = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
}


def _live_agent_skip_reason() -> str | None:
    """Return why a live-agent test cannot make an intentional provider call."""
    if os.environ.get("RUN_LIVE_AGENT_TESTS") != "1":
        return (
            "live_agent tests are disabled; set RUN_LIVE_AGENT_TESTS=1, "
            "AGENT_PROVIDER=openai|anthropic, AGENT_MODEL, and the matching "
            "provider credential to make a real API call"
        )

    provider = os.environ.get("AGENT_PROVIDER", "").strip().lower()
    credential_name = _LIVE_AGENT_PROVIDER_CREDENTIALS.get(provider)
    if credential_name is None:
        return (
            "live_agent tests require AGENT_PROVIDER=openai|anthropic, "
            "AGENT_MODEL, and the matching provider credential"
        )
    if not os.environ.get("AGENT_MODEL", "").strip():
        return (
            "live_agent tests require AGENT_MODEL plus "
            f"{credential_name} for AGENT_PROVIDER={provider}"
        )
    if not os.environ.get(credential_name, "").strip():
        return (
            f"live_agent tests require {credential_name} for AGENT_PROVIDER={provider}"
        )
    return None


@pytest.fixture
def live_agent_configuration() -> tuple[str, str]:
    """Provide explicitly enabled live-model configuration or skip before any call."""
    skip_reason = _live_agent_skip_reason()
    if skip_reason:
        pytest.skip(skip_reason)

    return (
        os.environ["AGENT_PROVIDER"].strip().lower(),
        os.environ["AGENT_MODEL"].strip(),
    )


@pytest.fixture
def conn(tmp_path):
    c = get_connection(tmp_path / "test.db")
    init_db(c)
    yield c
    c.close()


@pytest.fixture
def graph(conn):
    g = LineageGraph()
    g.load(conn)
    return g
