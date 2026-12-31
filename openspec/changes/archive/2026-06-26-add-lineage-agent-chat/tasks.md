# Tasks: add-lineage-agent-chat

## 0. Start

- [x] 0.1 Check out change and mark as in progress

## 1. Dependencies

- [x] 1.1 `cd tools/print-lineage && uv add langchain-core langchain-openai langchain-anthropic langgraph`
      Verify deps appear in `[project].dependencies` in `pyproject.toml`
      (Docker uses `pyproject.toml`, not `uv.lock`)
- [x] 1.2 Add to `tools/.env.example`:
      ```
      # LLM agent — set AGENT_PROVIDER to enable /agent/chat endpoint
      # Providers: openai, anthropic
      AGENT_PROVIDER=openai
      AGENT_MODEL=gpt-4o
      OPENAI_API_KEY=
      ANTHROPIC_API_KEY=
      ```

## 2. Backend — `agent.py`

- [x] 2.1 Write `src/lineage/agent.py` with `build_schema_context()`:
      - Iterate `NODE_META_SCHEMAS` to produce "Node types and fields" section
      - Append hardcoded edge semantics block (see `design.md` D5)
      - Return as a single string (called once at module load)
- [x] 2.2 Write `build_llm(provider, model) -> BaseChatModel`:
      - Lazy-import `ChatOpenAI` for `"openai"`, `ChatAnthropic` for `"anthropic"`
      - Raise `ValueError` for unknown provider (see `design.md` D4)
- [x] 2.3 Write `_to_lc_messages(history, current_message) -> list`:
      - Map `role="user"` → `HumanMessage`, `role="assistant"` → `AIMessage`
      - Append current message as final `HumanMessage`
      - Drop unknown roles silently (see `design.md` D12)
- [x] 2.4 Write `create_agent(conn, graph, llm) -> CompiledGraph`:
      - Build system prompt: `build_schema_context()` + tool guidance + role +
        today's date (see `design.md` D9 for full required content)
      - Define tool closures — all read-only, all return `list[dict]` with
        at minimum `{id, type, label}` per node (see `design.md` D10):
        - `list_projects_by_status(status: str)`:
          docstring: "Return all Project nodes with the given status. Valid
          values: planned, in_progress, blocked, paused, complete."
          impl: `list_nodes()` filtered by `type=Project`, then
          `meta["status"].lower() == status.lower()` (case-normalize both sides)
        - `search_lineage(query: str)`:
          docstring: "Full-text search over all node labels and tags. Returns
          up to 50 nodes of any type matching the query."
          impl: `search_nodes(conn, query)`
        - `list_nodes_by_type(node_type: str)`:
          docstring: "List all nodes of a given type (capped at 500). Valid
          types: Project, SourceLink, CADFile, SlicedFile, PrinterProject,
          GCodeFile, DocFile, Print, FilamentSpool."
          impl: `list_nodes(conn, NodeType(node_type))`; catch `ValueError`
          for bad type and return `[{"error": "Unknown node type: <value>"}]`
        - `get_node_lineage(node_id: str, depth: int = 3)`:
          docstring: "Return the ancestor and descendant lineage for a node,
          up to depth hops (max 10). Use to trace where a file came from or
          what was produced from it."
          impl: `graph.get_lineage(conn, node_id, depth=min(depth, 10))`;
          serialize as `[{"id", "type", "label", "meta"} for n in subgraph.nodes]`
          (nodes only — edges are excluded; see `design.md` D10)
      - Wire into `create_react_agent(llm, tools, prompt=system_prompt)`
        Note: `state_modifier` kwarg was removed in langgraph 1.2.6; use `prompt=`
      - Apply recursion limit: `agent.with_config({"recursion_limit": 10})`
        (see `design.md` D14)
- [~] 2.5 **n/a — deferred to follow-up; blocked on `update-filament-spool-tracking` merge**
      Add `find_prints_by_filament(brand, material, color)` tool to `create_agent`:
      docstring: "Return Print nodes that used a FilamentSpool matching the
      given brand, material, and/or color. Pass empty string for any argument
      to match any value on that dimension."
      impl:
      - `list_nodes(conn, NodeType.filament_spool)` filtered by meta fields
        (case-insensitive substring match; empty string matches any value)
      - `get_edges(conn, to_id=spool.id, edge_type=EdgeType.used_spool)` for each match
      - Return Print nodes (from `edge.from_id`) deduplicated by id

## 3. Backend — `api.py` wiring

- [x] 3.1 Add `_agent = None` module global; import `create_agent`, `build_llm`
      from `agent.py`
- [x] 3.2 In `lifespan`, after `_graph.load(_conn)`:
      ```python
      provider = os.environ.get("AGENT_PROVIDER", "").strip()
      if provider:
          try:
              model = os.environ.get("AGENT_MODEL", "gpt-4o")
              _agent = create_agent(_conn, _graph, build_llm(provider, model))
          except Exception:
              logging.getLogger(__name__).warning("Agent init failed; /agent/chat disabled", exc_info=True)
      ```
      Note: `_conn` is kept long-lived (module global, closed on shutdown) so
      agent tool closures can use it across requests. Per-request `get_conn()`
      remains for all other endpoints.
- [x] 3.3 Add Pydantic request/response models:
      ```python
      class ChatMessage(BaseModel):
          role: str  # "user" | "assistant"
          content: str

      class ChatRequest(BaseModel):
          message: str
          history: list[ChatMessage] = []

      class ChatSource(BaseModel):
          id: str
          type: str
          label: str

      class ChatResponse(BaseModel):
          reply: str
          sources: list[ChatSource]
      ```
- [x] 3.4 Add `POST /agent/chat` endpoint:
      - Return 503 `{"detail": "Agent not configured"}` if `_agent is None`
      - Convert history + message via `_to_lc_messages(request.history, request.message)`
      - Invoke: `result = await asyncio.to_thread(_agent.invoke, {"messages": lc_messages})`
      - Catch `GraphRecursionError` → return 200 with
        `reply="I couldn't complete that query — try rephrasing."`, `sources=[]`
      - Catch all other `Exception` during invoke → log ERROR, raise HTTP 502
        `{"detail": "Agent request failed — try again shortly"}` (see `design.md` D15)
      - Extract `reply`: content of the last `AIMessage` in `result["messages"]`
      - Extract `sources`: for each `ToolMessage` in result, try JSON-parse content;
        collect dicts with `{id, type, label}`, deduplicate by `id` (see D6)
      - Return `ChatResponse(reply=reply, sources=sources)`

## 4. Frontend — API client

- [x] 4.1 Add to `src/api/client.ts`:
      ```typescript
      export interface ChatMessage { role: 'user' | 'assistant'; content: string }
      export interface ChatSource { id: string; type: string; label: string }
      export interface ChatResponse { reply: string; sources: ChatSource[] }

      export const agentChat = (message: string, history: ChatMessage[]) =>
        req<ChatResponse>('POST', '/agent/chat', { message, history })
      ```

## 5. Frontend — API client types

- [x] 5.1 Add to `src/api/client.ts`:
      ```typescript
      export interface ChatMessage { role: 'user' | 'assistant'; content: string }
      export interface ChatSource  { id: string; type: string; label: string }

      // Sources are embedded per agent message (see design.md D13)
      export type UserEntry  = { role: 'user';      content: string }
      export type AgentEntry = { role: 'assistant'; content: string; sources: ChatSource[] }
      export type ChatEntry  = UserEntry | AgentEntry

      export interface ChatResponse { reply: string; sources: ChatSource[] }

      export const agentChat = (message: string, history: ChatMessage[]) =>
        req<ChatResponse>('POST', '/agent/chat', { message, history })
      ```

## 6. Frontend — Search page

- [x] 6.1 Keyword and AI sections are both always visible on the Search page
      (no tab toggle — user requested both sections visible simultaneously;
      `update-agent-chat-collapsible-sources` proposal drafted for source list UX)
- [x] 6.2 Implement AI panel state (no top-level `sources` state — embedded per message):
      - `const [entries, setEntries] = useState<ChatEntry[]>([])`
      - `const [aiInput, setAiInput] = useState('')`
      - `const [aiLoading, setAiLoading] = useState(false)`
      - `const [errorMsg, setErrorMsg] = useState<string | null>(null)`
- [x] 6.3 Implement submit handler:
      - Append `{role: 'user', content: aiInput}` to `entries`
      - Build `history: ChatMessage[]` from `entries` (flatten AgentEntry to
        `{role: 'assistant', content}` for the server; sources not sent back)
      - Call `agentChat(aiInput, history)`; set `aiLoading=true`, clear on complete
      - On success: append `{role: 'assistant', content: reply, sources}` to `entries`
      - On error (any status): set `errorMsg` to a human-readable message:
        - 503 → "Agent not available — check server configuration"
        - 502 → "Agent request failed — try again shortly"
        - Other → "Something went wrong — please try again"
      - Clear `aiInput`; clear `errorMsg` on next successful submit
- [x] 6.4 Render message history:
      - User messages: right-aligned bubble
      - Agent messages: left-aligned bubble; below each agent bubble render
        a compact "Sources" list (type badge + label as `/lineage/:id` link)
        only if `sources.length > 0`
      - Show a "Thinking…" placeholder bubble while `aiLoading` is true
      - Auto-scroll to bottom after each new entry (useEffect on entries)
- [x] 6.5 Render error banner: if `errorMsg` is set, show it above the input
      as a dismissible yellow warning band

## 7. Tests

### 7.0 Seed fixture

- [x] 7.0 Write `tests/fixtures/seed_agent.py` (or a pytest fixture in conftest)
      that inserts the canonical seed dataset from `design.md` D16 into a
      test `conn`. Used by all tool-level and integration tests that need real DB data.

### 7.1 CI marker

- [x] 7.1 Add `llm_available` skip marker to `tests/conftest.py`:
      ```python
      import os, pytest
      llm_available = pytest.mark.skipif(
          not os.environ.get("OPENAI_API_KEY") and not os.environ.get("ANTHROPIC_API_KEY"),
          reason="No LLM API key configured"
      )
      ```
      Mark any test that calls `build_llm` with a real provider or hits a live
      LLM with `@llm_available`.

### 7.2 Schema context

- [x] 7.2 `build_schema_context()` output contains all `NodeType` enum values
      and all `EdgeType` enum values

### 7.3 Tool docstrings

- [x] 7.3 Each tool function returned by `create_agent` has a non-empty `__doc__`
      (assert `tool.description` is not None/empty for each tool in the tools list)

### 7.4 `build_llm`

- [x] 7.4 `build_llm("unknown", "x")` raises `ValueError`
      (marked `@llm_available` only if it would instantiate a real client;
      the ValueError path does not need a key)

### 7.5 Tool unit tests (use seed fixture + real SQLite, no LLM)

- [x] 7.5a `list_projects_by_status("complete")` returns exactly the 2 complete
      projects (Hydro Tower, RC Car Body Kit); does not return Cable Organizer
- [x] 7.5b `list_projects_by_status("Complete")` (uppercase) returns same 2 nodes
      (case normalization)
- [x] 7.5c `list_projects_by_status("complete")` result dicts contain `{id, type, label}`
- [x] 7.5d `search_lineage("benchy")` returns nodes whose label contains "benchy"
- [x] 7.5e `list_nodes_by_type("Print")` returns all 3 Print nodes
- [x] 7.5f `list_nodes_by_type("Bogus")` returns `[{"error": "Unknown node type: Bogus"}]`
      (does not raise)
- [x] 7.5g `get_node_lineage(tower_base_print_id, depth=5)` returns a list of dicts
      (not a SubGraph); includes ancestor and descendant nodes in the chain
- [x] 7.5h `get_node_lineage("nonexistent-id", depth=3)` returns `[]` (not an error)

### 7.6 Endpoint integration (mocked agent, no LLM)

- [x] 7.6a `POST /agent/chat` returns 503 when `_agent` is None
      (monkeypatch `AGENT_PROVIDER=""`)
- [x] 7.6b `POST /agent/chat` with monkeypatched `_agent` that returns a
      fake result returns `{reply: str, sources: list}` JSON with status 200
- [x] 7.6c Sources deduplication: if two ToolMessages both return node id "abc",
      it appears once in `sources`
- [x] 7.6d `POST /agent/chat` when `_agent.invoke` raises `GraphRecursionError`
      returns 200 with the retry-prompt reply and `sources=[]`
- [x] 7.6e `POST /agent/chat` when `_agent.invoke` raises a generic `Exception`
      returns 502

### 7.7 Frontend (Vitest)

- [x] 7.7a Both "Keyword" and "Ask AI" sections render without any click
      (no tab toggle — both sections always visible)
- [x] 7.7b "Keyword" section renders the existing search `<input>` and submit button
- [x] 7.7c "Ask AI" section renders the chat input and a submit button
- [x] 7.7d While `aiLoading` is true, the submit button is disabled and a
      "Thinking…" placeholder is shown
- [x] 7.7e A 503 response from `agentChat` displays the "not available" error message

## 8. Smoke test

Prerequisite: load seed data from `design.md` D16 into the running DB before
running these tests. All expected replies assume the canonical fixture.

- [x] 8.1 Set `AGENT_PROVIDER=openai`, `AGENT_MODEL=gpt-4o`, `OPENAI_API_KEY`
      in `tools/.env`; `docker compose up`
- [x] 8.2 Navigate to `/search` — both Keyword and Ask AI sections visible
- [x] 8.3 Q1: "What projects are complete?" → agent replied with project names;
      sources shown below the reply
- [~] 8.4 Q2: "Which prints used Egeloo filament?" — **n/a** — blocked on
      `update-filament-spool-tracking` merge (tool not yet implemented)
- [x] 8.5 Q3: "Find anything related to benchy" → agent replied referencing
      benchy nodes; sources shown
- [x] 8.6 Q4 (multi-turn): multi-turn conversation context maintained across turns
- [x] 8.7 Q5 (out-of-scope): out-of-scope query declined gracefully, no tools called
- [x] 8.8 Keyword search unaffected — FTS results table works as before
- [x] 8.9 Restart without `AGENT_PROVIDER`; "not available" error shown on submit
