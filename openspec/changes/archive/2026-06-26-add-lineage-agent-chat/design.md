# Design: add-lineage-agent-chat

## Decision Log

### D1 — Agent lives in existing FastAPI, not a sidecar

**Options considered:**
- A: Add agent module + endpoint to existing `print-lineage` FastAPI app
- B: New `lineage-agent` sidecar service with its own Docker container

**Decision: A — extend existing app.**

Rationale: first pass is explicitly "basic"; no new Docker service, no new
port, no shared-SQLite coordination concern. Shared `_conn` / `_graph` globals
give the agent direct read access. Refactor to sidecar is a clean lift-and-shift
once tool functions and prompts are validated.

---

### D2 — Tool injection via closure factory, not module-level import

`_conn` and `_graph` are module-level globals in `api.py` (initialized in
`lifespan`). Importing them directly from `agent.py` would capture `None`
(before lifespan runs) and create a circular import.

**Decision:** `agent.py` exposes `create_agent(conn, graph, llm)`. Tool
functions are defined as closures inside this factory:

```python
def create_agent(conn, graph, llm):
    @tool
    def list_projects_by_status(status: str) -> list[dict]:
        ...  # closes over conn
    tools = [list_projects_by_status, ...]
    return create_react_agent(llm, tools, state_modifier=SYSTEM_PROMPT)
```

Called once from `lifespan` in `api.py` after `_conn` and `_graph` are ready.

---

### D3 — Async bridging via `asyncio.to_thread`

FastAPI endpoints are `async def`. LangGraph's `create_react_agent` is sync
by default. Calling it directly from an async endpoint would block the event
loop.

**Decision:** `asyncio.to_thread(agent.invoke, state)` in the endpoint body.
This is two lines, requires no redesign of the tools, and can be upgraded to
async LangGraph tools in a future change.

---

### D4 — LLM provider hot-swap via env vars

**Decision:** `AGENT_PROVIDER` (e.g. `openai`, `anthropic`) +
`AGENT_MODEL` (e.g. `gpt-4o`, `claude-sonnet-4-6`) control which LangChain
adapter is instantiated at startup. First-pass default: `openai` / `gpt-4o`.

`build_llm()` lazy-imports the adapter so unused providers don't need to be
installed:

```python
def build_llm(provider: str, model: str) -> BaseChatModel:
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model=model)
    elif provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model=model)
    raise ValueError(f"Unknown AGENT_PROVIDER: {provider!r}")
```

Both `langchain-openai` and `langchain-anthropic` are added as deps so either
works without an extra install step.

---

### D5 — Schema context: auto-generate node fields, hardcode edge semantics

`build_schema_context()` iterates `NODE_META_SCHEMAS` to produce node type →
field descriptions at module load. This avoids drift when new fields are added
to Pydantic models.

Edge semantics (which types connect via which edge, directionality) are NOT
derivable from `NODE_META_SCHEMAS` or `EdgeType` enum values alone — they are
domain knowledge. These are written as a hardcoded block in the system prompt.
They change only when a new OpenSpec change adds an edge type, at which point
the block must be updated as part of that change.

Edge semantics block (current):
```
EDGES (from_node --[EDGE_TYPE]--> to_node):
  Project          --[INCLUDES]-->      PrinterProject
  Project          --[REFERENCES]-->    SourceLink        (props.role: inspiration/base/remix)
  Project          --[DOCUMENTED_BY]--> DocFile
  CADFile          --[DERIVED_FROM]-->  SourceLink
  CADFile          --[SLICED_TO]-->     SlicedFile
  SlicedFile       --[PART_OF]-->       PrinterProject
  PrinterProject   --[SPAWNED]-->       GCodeFile
  CADFile          --[EXPORTED_TO]-->   GCodeFile
  GCodeFile        --[PRINTED_AS]-->    Print
  Print            --[USED_SPOOL]-->    FilamentSpool     (props.sequence for multi-spool prints)
  Any node         --[DOCUMENTED_BY]--> DocFile
```

---

### D6 — Sources extraction from ToolMessage output

After `agent.invoke()`, the returned state contains a `messages` list. Tool
invocations produce `ToolMessage` objects whose `content` is the JSON-encoded
tool return value. To populate `sources`:

1. Filter output messages for `ToolMessage` instances
2. Parse each `content` as JSON (tool functions return `list[dict]` with `id`,
   `type`, `label` keys)
3. Deduplicate by `id`
4. Return as `sources` in the response

Tool functions MUST return dicts with at least `{id, type, label}` for this
to work. Tools that return no nodes (e.g. an empty search) contribute nothing
to sources.

---

### D7 — Agent disabled gracefully when unconfigured

**Decision:** `_agent = None` at module level. `lifespan` attempts to build
the LLM and agent; catches `Exception`, logs at WARNING, leaves `_agent = None`.
The `/agent/chat` endpoint returns HTTP 503 `{"detail": "Agent not configured"}`.
The rest of the API is unaffected.

This means the app starts cleanly in environments without LLM API keys (CI,
local dev without the key set).

---

### D9 — System prompt content

The system prompt is a `SystemMessage` passed via `state_modifier` to
`create_react_agent`. It MUST contain all of the following sections, in order:

```
1. ROLE
   You are a read-only assistant for a personal 3D printing lineage tracker.
   You help the user query their print history, projects, files, and filament
   usage. You MUST NOT invent data — only report what the tools return.
   If a question is unrelated to 3D printing or the lineage database, say so
   clearly and offer to help with a lineage-related question instead.

2. TODAY'S DATE
   Today is {date}. Use this when reasoning about "recent", "last week",
   "this month", etc. Node timestamps are ISO-8601 UTC in the `created_at`
   and `updated_at` fields.

3. SCHEMA
   {build_schema_context() output}

4. TOOLS — when to use each
   list_projects_by_status(status)
     Use for: "What projects are complete?", "What am I working on?"
     Status values: planned, in_progress, blocked, paused, complete
     Returns: list of Project nodes matching that status.

   search_lineage(query)
     Use for: label/tag keyword searches across all node types.
     "Find anything related to benchy", "What nodes mention hydro?"
     Returns: up to 50 nodes (any type) matching FTS query.

   list_nodes_by_type(node_type)
     Use for: "Show me all prints", "List my filament spools".
     Valid types: Project, SourceLink, CADFile, SlicedFile, PrinterProject,
       GCodeFile, DocFile, Print, FilamentSpool
     Note: capped at 500 nodes. If the user likely has more, say so.

   get_node_lineage(node_id, depth=3)
     Use for: tracing ancestry/descendants of a specific node.
     "What's the source file for this print?", "What did this CAD file produce?"
     Depth 3 is usually enough; use up to 10 for deep chains.

   find_prints_by_filament(brand, material, color)
     Use for: "Which prints used Egeloo filament?", "What did I print with PLA?"
     Pass empty string "" for any argument to wildcard that dimension.
     Returns: Print nodes that used a matching FilamentSpool.

5. RESPONSE FORMAT
   - Use node labels (not IDs) in prose answers.
   - If you found no results, say so explicitly; do not guess.
   - Keep replies concise. List items as bullets when there are 3 or more.
   - If a query requires a tool not yet available, say what information is
     missing rather than guessing.
```

The `{date}` placeholder is injected at agent-creation time using
`datetime.now(UTC).strftime("%Y-%m-%d")`. The system prompt is built once
in `create_agent()` and stored as a module-level constant — it does not
change per-request.

---

### D10 — Tool return format contract

All tool functions MUST return `list[dict]` where each dict contains AT MINIMUM:

```python
{"id": str, "type": str, "label": str}
```

Additional keys (e.g. `meta`, `created_at`) MAY be included to give the LLM
richer context for reasoning, but are not required for sources extraction.

**`get_node_lineage` special case**: `graph.get_lineage()` returns a `SubGraph`
(nodes + edges). The tool wrapper MUST serialize only the nodes list:

```python
@tool
def get_node_lineage(node_id: str, depth: int = 3) -> list[dict]:
    """..."""
    subgraph = graph.get_lineage(conn, node_id, depth=min(depth, 10))
    return [{"id": n.id, "type": n.type.value, "label": n.label,
             "meta": n.meta} for n in subgraph.nodes]
```

Edges are not returned to the LLM — they add noise without improving answers.

**`list_nodes_by_type` must validate the type argument**: if the LLM passes
an invalid type string, `NodeType(node_type)` raises `ValueError`. The tool
must catch this and return `[{"error": "Unknown node type: <value>"}]` rather
than propagating an exception into the agent.

**Tool docstrings are spec**: the `@tool` decorator uses the function docstring
as the tool description given to the LLM. Each tool MUST have a docstring
that matches the "when to use each" guidance in D9. Docstring quality directly
determines whether the LLM picks the correct tool.

---

### D11 — CI test isolation for LLM-dependent tests

Tests that instantiate a real LLM provider (`build_llm`) or call `/agent/chat`
with a live model MUST be marked `@pytest.mark.llm` and skipped by default in
CI unless `OPENAI_API_KEY` (or `ANTHROPIC_API_KEY`) is present.

```python
# conftest.py addition
import pytest, os
llm_available = pytest.mark.skipif(
    not os.environ.get("OPENAI_API_KEY") and not os.environ.get("ANTHROPIC_API_KEY"),
    reason="No LLM API key configured"
)
```

Unit tests for tool functions use a real SQLite DB (same `conn` fixture from
`conftest.py`) and do NOT require LLM keys — they test the tool logic directly.
Mocked-agent endpoint tests (6.4) use `monkeypatch` and also require no key.

---

### D12 — History conversion: `ChatMessage` → LangChain messages

`ChatRequest.history` (list of `{role, content}` dicts) must be converted to
LangChain message objects before passing to the agent:

```python
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

def _to_lc_messages(history: list[ChatMessage], current: str) -> list:
    msgs = []
    for m in history:
        if m.role == "user":
            msgs.append(HumanMessage(content=m.content))
        elif m.role == "assistant":
            msgs.append(AIMessage(content=m.content))
        # unknown roles are silently dropped
    msgs.append(HumanMessage(content=current))
    return msgs
```

The system prompt is injected via `state_modifier`, not prepended here.

---

### D13 — Sources are per-message, embedded in message state

Sources from a tool call belong to the AI reply that triggered it, not to the
session. The frontend `messages` array should use a union type:

```typescript
type UserMessage  = { role: 'user';      content: string }
type AgentMessage = { role: 'assistant'; content: string; sources: ChatSource[] }
type ChatEntry = UserMessage | AgentMessage
```

`sources` is embedded in the `AgentMessage` and rendered inline below each
AI bubble. The top-level `sources` state is removed. This prevents the "last
reply overwrites sources" bug and gives a coherent multi-turn UX.

---

### D14 — ReAct agent safety: recursion limit

`create_react_agent` accepts a `recursion_limit` parameter (LangGraph ≥ 0.2)
or the graph can be compiled with `checkpointer=None, interrupt_before=[]`
and a step cap. Set `recursion_limit=10` — enough for any reasonable lineage
query (most complete in 1-3 tool calls) while preventing runaway loops:

```python
agent = create_react_agent(llm, tools, state_modifier=SYSTEM_PROMPT)
# Compile with recursion limit
compiled = agent.with_config({"recursion_limit": 10})
return compiled
```

If the limit is hit, LangGraph raises `GraphRecursionError`. The endpoint
must catch this and return a 200 with `reply = "I couldn't complete that
query — try rephrasing or breaking it into smaller questions."` and
`sources = []`.

---

### D15 — LLM API call failure handling

If the LLM provider returns an error during `.invoke()` (rate limit, auth
failure, network timeout), the exception propagates through `asyncio.to_thread`
as a Python exception. The endpoint must catch this:

```python
try:
    result = await asyncio.to_thread(_agent.invoke, {"messages": lc_messages})
except Exception:
    logger.error("Agent invocation failed", exc_info=True)
    raise HTTPException(502, "Agent request failed — try again shortly")
```

This returns HTTP 502 (upstream failure), not 500 (our bug), which is
semantically correct and gives the UI a clear signal.

---

### D16 — Test seed data (canonical fixture)

All integration tests for tool functions and all smoke tests use the following
seed dataset. This is the reference fixture — smoke testers should load it
before running 7.x tests. A helper script or fixture function is the expected
delivery mechanism (see task 6.0).

**Projects:**
| Label | Status |
|---|---|
| Hydro Tower | complete |
| RC Car Body Kit | complete |
| Cable Organizer | in_progress |
| Raspberry Pi Case | planned |

**FilamentSpools:**
| Label | brand | material | color | spool_index |
|---|---|---|---|---|
| Egeloo PLA Black #1 | Egeloo | PLA | Black | 1 |
| Bambu PLA White #1 | Bambu | PLA | White | 1 |

**Prints:**
| Label | date | result | spool used |
|---|---|---|---|
| Tower base v1 | 2026-06-01 | success | Egeloo PLA Black #1 |
| RC body v2 | 2026-06-10 | success | Bambu PLA White #1 |
| Cable clip | 2026-06-15 | fail | (none) |

**GCodeFile + lineage chain (for lineage traversal tests):**
- `benchy.gcode` (GCodeFile) → PRINTED_AS → `Benchy calibration` (Print)
- `tower_base.FCStd` (CADFile) → SLICED_TO → `tower_base.3mf` (SlicedFile)
  → PART_OF → `Hydro Tower build` (PrinterProject)
- `Hydro Tower` (Project) → INCLUDES → `Hydro Tower build` (PrinterProject)
- `Hydro Tower build` (PrinterProject) → SPAWNED → `tower_base.gcode` (GCodeFile)
  → PRINTED_AS → `Tower base v1` (Print)
- `Tower base v1` (Print) → USED_SPOOL → `Egeloo PLA Black #1` (FilamentSpool)

**Sample query transcripts against this fixture:**

*Q1: "What projects are complete?"*
- Tool called: `list_projects_by_status("complete")`
- Expected reply shape: names "Hydro Tower" and "RC Car Body Kit"; does NOT mention Cable Organizer or Raspberry Pi Case
- Expected sources: 2 Project nodes (Hydro Tower, RC Car Body Kit)

*Q2: "Which prints used Egeloo filament?"*
- Tool called: `find_prints_by_filament(brand="Egeloo", material="", color="")`
- Expected reply shape: names "Tower base v1"; does NOT mention RC body v2 (Bambu)
- Expected sources: Print node (Tower base v1) + FilamentSpool node (Egeloo PLA Black #1)

*Q3: "Find anything related to benchy"*
- Tool called: `search_lineage("benchy")`
- Expected reply shape: mentions "benchy.gcode" and/or "Benchy calibration"
- Expected sources: those 2 nodes

*Q4: "What's the full lineage of the Hydro Tower project?"*
- Tool sequence: `search_lineage("Hydro Tower")` → get id → `get_node_lineage(id, depth=5)`
- Expected reply shape: describes the chain from Project → PrinterProject → GCodeFile → Print → FilamentSpool
- Expected sources: all nodes in the chain

*Q5: "How many prints have I recorded?"*
- Tool called: `list_nodes_by_type("Print")`
- Expected reply shape: "You have 3 prints recorded: Tower base v1, RC body v2, Cable clip"
- Expected sources: 3 Print nodes

*Q6: "What's the weather in San Francisco?"*
- Tool called: none
- Expected reply shape: agent declines, mentions it can only help with lineage data
- Expected sources: []

*Q7 (multi-turn): Turn 1: "What's in progress?" → Turn 2: "Tell me more about it"*
- Turn 1 tool: `list_projects_by_status("in_progress")` → "Cable Organizer"
- Turn 2 tool: `search_lineage("Cable Organizer")` → lineage nodes
- Expected: agent uses history context from turn 1 to understand "it" refers to Cable Organizer

---

### D8 — `find_prints_by_filament` gated on filament-spool PR

The multi-spool model (multiple `USED_SPOOL` edges per Print with
`props.sequence`) exists on `copilot/update-filament-spool-tracking` (open PR).
Current `dev` has single-spool model.

**Decision:** implement this tool only after that PR merges to `dev`. The tool
stub is included in tasks.md as a blocked task. Traversal logic:

```python
# 1. Find matching FilamentSpool nodes by meta fields
spools = [n for n in list_nodes(conn, NodeType.filament_spool)
          if matches(n.meta, brand, material, color)]
# 2. Find Print nodes via USED_SPOOL edges (to_id = spool.id)
edges = [e for s in spools
           for e in get_edges(conn, to_id=s.id, edge_type=EdgeType.used_spool)]
prints = [get_node(conn, e.from_id) for e in edges]
```

`get_edges()` already supports `edge_type` filter — no new db helper needed.
