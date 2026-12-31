# Spec Delta: print-lineage — Add Lineage Agent Chat

Change: `add-lineage-agent-chat`

---

## ADDED Requirements

### Requirement: LLM Agent Chat Endpoint

The system SHALL expose a `POST /agent/chat` endpoint that accepts a
natural-language message and optional conversation history, invokes a
LangGraph ReAct agent grounded in the lineage DB, and returns a plain-text
reply with a list of source nodes referenced during reasoning.

The endpoint SHALL return HTTP 503 with `{"detail": "Agent not configured"}`
when `AGENT_PROVIDER` is not set or agent initialization failed at startup.
It SHALL NOT return 500 for missing configuration — this is an expected
operational state (e.g. CI, dev without LLM keys).

Request schema:
```json
{
  "message": "What projects are complete?",
  "history": [
    {"role": "user",      "content": "..."},
    {"role": "assistant", "content": "..."}
  ]
}
```

Response schema:
```json
{
  "reply": "You have 3 complete projects: ...",
  "sources": [
    {"id": "uuid", "type": "Project", "label": "Living Room Organizer"}
  ]
}
```

#### Scenario: Question about project status (canonical fixture)
- **GIVEN** the DB contains "Hydro Tower" (complete), "RC Car Body Kit" (complete),
  "Cable Organizer" (in_progress), "Raspberry Pi Case" (planned)
- **WHEN** a client sends `POST /agent/chat` with `{"message": "What projects are complete?", "history": []}`
- **THEN** the `reply` names "Hydro Tower" and "RC Car Body Kit"; it does NOT
  mention Cable Organizer or Raspberry Pi Case; `sources` contains both Project nodes

#### Scenario: Stateless — history is client responsibility
- **GIVEN** a multi-turn conversation
- **WHEN** the client sends message N with `history` containing messages 1…N-1
- **THEN** the agent uses the full history for context, and the server retains
  no session state between requests

#### Scenario: 503 when not configured
- **GIVEN** `AGENT_PROVIDER` is not set in the environment
- **WHEN** a client sends `POST /agent/chat`
- **THEN** the response status is 503 and the body is
  `{"detail": "Agent not configured"}`

#### Scenario: App starts without LLM keys
- **GIVEN** `AGENT_PROVIDER` is not set
- **WHEN** the API starts up
- **THEN** all other endpoints (`/nodes`, `/search`, `/projects`, etc.) respond
  normally; no startup error is raised

---

### Requirement: Agent Tool Set — Lineage DB Query Tools

The LangGraph ReAct agent SHALL have access to the following read-only tools.
All tools MUST be read-only; no tool may mutate nodes, edges, or any DB state.

**`list_projects_by_status(status)`** — returns all Project nodes whose
`meta.status` matches the given value (case-insensitive). Valid values mirror
`ProjectStatus` enum: `planned`, `in_progress`, `blocked`, `paused`, `complete`.

**`search_lineage(query)`** — full-text search over node labels and tags via
the existing FTS5 index. Returns up to 50 matching nodes of any type.

**`list_nodes_by_type(node_type)`** — returns all nodes of the given type.
Valid values mirror `NodeType` enum values.

**`get_node_lineage(node_id, depth)`** — returns the ancestor and descendant
subgraph for a node up to `depth` hops (default 3, max 10). Only lineage
edges are followed (SPAWNED, DERIVED_FROM, SLICED_TO, PART_OF, EXPORTED_TO,
PRINTED_AS, USED_SPOOL).

**`find_prints_by_filament(brand, material, color)`** — returns Print nodes
that used FilamentSpool nodes matching the given criteria (partial/empty
values act as wildcards). Traverses `USED_SPOOL` edges from matching spools
back to Print nodes. *Requires `update-filament-spool-tracking` to be merged.*

#### Scenario: Status query uses correct tool (canonical fixture)
- **GIVEN** "Cable Organizer" has `meta.status = "in_progress"`
- **WHEN** the agent receives "Which projects are in progress?"
- **THEN** it invokes `list_projects_by_status("in_progress")`, the reply names
  "Cable Organizer", and `sources` contains that Project node

#### Scenario: Status argument is case-insensitive
- **WHEN** the agent calls `list_projects_by_status("Complete")` (uppercase)
- **THEN** the result is identical to calling it with `"complete"`

#### Scenario: FTS search (canonical fixture)
- **GIVEN** nodes labelled "benchy.gcode" and "Benchy calibration" exist
- **WHEN** the agent receives "Find anything related to benchy"
- **THEN** it invokes `search_lineage("benchy")` and the reply references both nodes

#### Scenario: Lineage traversal (canonical fixture)
- **GIVEN** the Hydro Tower lineage chain exists (Project → PrinterProject →
  GCodeFile → Print → FilamentSpool)
- **WHEN** the agent receives "What's the full lineage of the Hydro Tower project?"
- **THEN** it calls `search_lineage("Hydro Tower")` to get the id, then
  `get_node_lineage(id, depth=5)`, and the reply describes the chain from
  Project through to the FilamentSpool

#### Scenario: Multi-turn follow-up uses history
- **GIVEN** turn 1: "What's in progress?" → reply: "Cable Organizer"
- **WHEN** turn 2: "Tell me more about it" is sent with history containing turn 1
- **THEN** the agent identifies "it" as Cable Organizer from history context
  (without needing the user to repeat the name) and calls tools to retrieve detail

#### Scenario: Out-of-scope query is declined gracefully
- **WHEN** the agent receives "What's the weather in San Francisco?"
- **THEN** it calls no tools, replies that it can only help with lineage data,
  and returns `sources = []`

#### Scenario: Empty DB — no matching nodes
- **GIVEN** no Project nodes exist with `meta.status = "complete"`
- **WHEN** the agent receives "What projects are complete?"
- **THEN** the reply states that no complete projects were found; it does NOT
  invent project names

#### Scenario: All tools are read-only
- **WHEN** any agent tool is invoked
- **THEN** no node, edge, or DB record is created, updated, or deleted

---

### Requirement: System Prompt and Behavioral Constraints

The agent MUST be initialized with a system prompt (injected via LangGraph's
`state_modifier`) that includes all of the following:

1. **Role**: read-only assistant for a 3D printing lineage tracker; must not
   invent data; must decline out-of-scope questions gracefully.
2. **Date context**: today's date in `YYYY-MM-DD` format, injected at agent
   creation time. Required for queries using relative time ("recent", "last week").
3. **Schema description**: auto-generated from `NODE_META_SCHEMAS` (node types
   and their fields) plus the hardcoded edge semantics block (see `design.md` D5).
4. **Tool guidance**: for each tool, when to use it and what it returns
   (see `design.md` D9 for the full required content).
5. **Response format**: use node labels (not IDs) in prose; state explicitly when
   no results are found; cap list replies at bullets for 3+ items.

The system prompt MUST be constructed once in `create_agent()` and applied
uniformly to all requests.

#### Scenario: Out-of-scope query declined without tool calls
- **WHEN** the agent receives a question unrelated to 3D printing or the
  lineage database (e.g. "What's the weather?", "Write me a poem")
- **THEN** the agent calls no tools, returns a polite decline explaining it
  can only help with lineage data, and `sources = []`

#### Scenario: No-data answer states absence explicitly
- **WHEN** a tool returns zero results for a valid query
- **THEN** the reply states that no matching data was found; it does NOT
  invent entity names or fabricate plausible-sounding results

#### Scenario: Date-relative query uses injected date
- **GIVEN** today is 2026-06-22 and two prints exist: one dated 2026-06-15
  and one dated 2026-05-01
- **WHEN** the agent receives "What did I print this month?"
- **THEN** the reply references the 2026-06-15 print and not the May print

---

### Requirement: Tool Return Format Contract

All agent tool functions MUST return `list[dict]`. Each dict MUST contain at
minimum `{"id": str, "type": str, "label": str}`. Tools MAY include additional
keys (e.g. `meta`) to give the LLM richer context.

Tools that encounter an invalid argument (e.g. unknown `node_type`) MUST return
`[{"error": "<description>"}]` rather than raising an exception into the agent.

Tools MUST have non-empty `@tool` docstrings that describe when to use the tool,
what arguments mean, and what the tool returns. These docstrings are the primary
signal the LLM uses to select between tools.

#### Scenario: Invalid node type returns error dict, not exception
- **WHEN** the agent calls `list_nodes_by_type("Bogus")`
- **THEN** the tool returns `[{"error": "Unknown node type: Bogus"}]` and the
  agent incorporates this into its reply rather than crashing

#### Scenario: `get_node_lineage` returns flat node list, not SubGraph
- **WHEN** `get_node_lineage` is called for any valid node
- **THEN** the tool returns a list of dicts (one per node in the subgraph);
  edge objects are NOT included in the return value

---

### Requirement: Provider-Agnostic LLM Configuration

The agent SHALL support multiple LLM providers selectable via environment
variable, with no provider hard-coded. Supported providers for first pass:
`openai`, `anthropic`. The API SHALL start normally if no provider is
configured; only the `/agent/chat` endpoint is affected.

| Env var          | Purpose                                  | Default   |
|------------------|------------------------------------------|-----------|
| `AGENT_PROVIDER` | LLM provider name (`openai`/`anthropic`) | _(unset)_ |
| `AGENT_MODEL`    | Model identifier for the chosen provider | `gpt-4o`  |
| `OPENAI_API_KEY` | Required when `AGENT_PROVIDER=openai`    | _(unset)_ |
| `ANTHROPIC_API_KEY` | Required when `AGENT_PROVIDER=anthropic` | _(unset)_ |

#### Scenario: OpenAI provider
- **GIVEN** `AGENT_PROVIDER=openai`, `AGENT_MODEL=gpt-4o`, and a valid
  `OPENAI_API_KEY`
- **WHEN** the API starts
- **THEN** `/agent/chat` is operational using GPT-4o

#### Scenario: Anthropic provider
- **GIVEN** `AGENT_PROVIDER=anthropic`, `AGENT_MODEL=claude-sonnet-4-6`, and
  a valid `ANTHROPIC_API_KEY`
- **WHEN** the API starts
- **THEN** `/agent/chat` is operational using Claude Sonnet

#### Scenario: Unknown provider logged, endpoint disabled
- **GIVEN** `AGENT_PROVIDER=ollama` (unsupported)
- **WHEN** the API starts
- **THEN** a WARNING is logged, `_agent` remains `None`, and `/agent/chat`
  returns 503

---

### Requirement: Ask AI Tab on Search Page

The Search page SHALL expose a tab toggle between "Keyword" (existing FTS
search) and "Ask AI" (agent chat). The existing keyword search behaviour SHALL
be fully preserved under its tab.

The Ask AI tab SHALL display:
- A text input and submit button for the current message
- A scrollable message history (user and assistant turns)
- A "Sources" list below the chat showing node type, label, and a link to
  the lineage view (`/lineage/:id`) for each referenced node

The frontend SHALL maintain conversation history in component state
(stateless on the server). History is cleared on page reload.

#### Scenario: Keyword tab preserved
- **WHEN** a user navigates to `/search` and selects the "Keyword" tab
- **THEN** the FTS search form and results table behave identically to before
  this change

#### Scenario: Ask AI tab sends history
- **GIVEN** a two-turn conversation ("What projects are complete?" → reply;
  "Which one is most recent?" → ?)
- **WHEN** the user submits the second message
- **THEN** the request body includes both prior turns in `history` so the
  agent can use them as context

#### Scenario: Sources embedded per agent reply (not global)
- **GIVEN** a two-turn conversation where turn 1 returns 2 source nodes and
  turn 2 returns 3 different source nodes
- **WHEN** both replies are displayed in the chat history
- **THEN** each AI bubble shows only its own sources; turn 1 sources remain
  visible below turn 1's bubble (they are not overwritten by turn 2)

#### Scenario: Sources link to lineage
- **GIVEN** the agent reply references a Project node with id `abc`
- **WHEN** the user clicks the source in the Sources list
- **THEN** they are navigated to `/lineage/abc`

#### Scenario: Loading state shown during agent call
- **WHEN** the user submits a question and the agent is processing
- **THEN** the submit button is disabled and a "Thinking…" placeholder is
  visible; no partial results are shown until the reply arrives

#### Scenario: Not-configured state shown in UI
- **GIVEN** the API returns 503 for `/agent/chat`
- **WHEN** the user submits a question on the Ask AI tab
- **THEN** a yellow error message "Agent not available — check server
  configuration" is shown above the input; prior messages are retained

#### Scenario: LLM failure surfaced to user
- **GIVEN** the API returns 502 for `/agent/chat`
- **WHEN** the user submits a question on the Ask AI tab
- **THEN** a yellow error message "Agent request failed — try again shortly"
  is shown; prior messages are retained
