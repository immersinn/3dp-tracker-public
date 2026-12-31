---
status: proposed
change-id: add-lineage-agent-chat
depends-on: update-filament-spool-tracking
---

# Change: Add Lineage Agent Chat

## Why

The lineage DB holds rich, queryable data — project status, print history,
filament usage, lineage chains — but accessing it requires knowing which REST
endpoint to call, what node types exist, and how edges connect them. A
natural-language agent removes that friction: "What projects are complete?"
and "Which prints used Egeloo filament?" become direct questions rather than
filtered API calls.

The first pass is deliberately narrow: an AI search tool grounded in the
existing SQLite DB, with no persistent state and no new infrastructure.

## What Changes

### Backend (`tools/print-lineage/`)

**New deps**
- `langchain-core`, `langchain-openai`, `langchain-anthropic`, `langgraph`
  added to `[project].dependencies` in `pyproject.toml`
- `AGENT_PROVIDER`, `AGENT_MODEL`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`
  added to `tools/.env.example` (all optional; agent endpoint returns 503 if
  not configured)

**New module: `src/lineage/agent.py`**
- `build_schema_context()` — generates a schema description string at module
  load from `NODE_META_SCHEMAS` (node types + fields) plus a hardcoded edge
  semantics block (which types connect via which edge). This is the only
  source of schema truth fed to the LLM.
- `build_llm(provider, model) → BaseChatModel` — factory; lazy-imports the
  right LangChain adapter (`ChatOpenAI` or `ChatAnthropic`) based on
  `AGENT_PROVIDER`. Raises `ValueError` for unknown providers.
- `create_agent(conn, graph, llm) → CompiledGraph` — defines tool functions
  as closures over `conn` and `graph`, then returns a LangGraph ReAct agent.
  Tool set (first pass):
  - `list_projects_by_status(status)` — filters Project nodes by `meta.status`
  - `search_lineage(query)` — wraps FTS5 `search_nodes()`
  - `list_nodes_by_type(node_type)` — wraps `list_nodes()`
  - `get_node_lineage(node_id, depth)` — wraps `graph.get_lineage()`
  - `find_prints_by_filament(brand, material, color)` — traverses
    `USED_SPOOL` edges from matching FilamentSpool nodes back to Print nodes;
    **blocked on `update-filament-spool-tracking` merging** (multi-spool model)

**Modified: `src/lineage/api.py`**
- Module-level `_agent = None`; built once in `lifespan` when `AGENT_PROVIDER`
  is set (failure is logged and caught; app still starts with agent disabled)
- New endpoint `POST /agent/chat`:
  - Request: `{message: str, history: [{role: str, content: str}]}`
  - Returns HTTP 503 if `_agent is None`
  - Invokes agent via `asyncio.to_thread(agent.invoke, {...})` to avoid
    blocking the event loop
  - Parses `ToolMessage` objects from the agent output to collect source nodes
  - Response: `{reply: str, sources: [{id: str, type: str, label: str}]}`

### Frontend (`tools/print-lineage-ui/`)

**Modified: `src/api/client.ts`**
- New export `agentChat(message, history)` → `POST /agent/chat` (uses
  existing `BASE` / `VITE_API_URL`; no new env var needed)

**Modified: `src/pages/Search.tsx`**
- Tab toggle state `useState<'keyword' | 'ai'>('keyword')`
- "Keyword" tab: existing FTS search form and results table, unchanged
- "Ask AI" tab: chat input, scrollable message history (user + assistant
  bubbles), source node list with links to `/lineage/:id`
- Frontend holds `messages` state for display only (stateless on server)

## Impact

- No DB schema changes
- No new Docker services; no new ports
- No new frontend env vars
- Agent endpoint is opt-in: app runs normally without LLM keys configured
- `find_prints_by_filament` tool is gated behind `update-filament-spool-tracking`
  merge (multi-spool USED_SPOOL model with `sequence` prop)

## Out of Scope

- Session persistence (tracked in `add-agent-session-memory`)
- Streaming responses (SSE / chunked transfer)
- Agent-initiated writes (all tools are read-only)
- User-facing provider/model switching (controlled by env vars only)
- Auth on the agent endpoint

## Open Decisions

The following are explicitly deferred to first-pass implementation limits,
not unresolved unknowns:

- **History length cap**: no server-side truncation in first pass; known
  limitation documented in `design.md`. Follow-on: session memory change.
- **`list_nodes_by_type` pagination**: silently caps at 500 nodes; tool
  docstring and system prompt acknowledge this limit.
- **Streaming**: deferred; round-trip JSON is sufficient for first pass.
