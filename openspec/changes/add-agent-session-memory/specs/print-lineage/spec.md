# Spec Delta: print-lineage — Add Agent Session Memory

Change: `add-agent-session-memory`

---

## ADDED Requirements

### Requirement: Agent Session Persistence

The system SHALL persist agent conversations server-side in two SQLite tables:
`agent_sessions` (id, created_at, updated_at) and `agent_messages` (id,
session_id, role, content, sources_json, created_at). The `POST /agent/chat`
endpoint SHALL accept an optional `session_id`; when provided, both the user
message and the agent reply SHALL be appended to that session's message
history. When `session_id` is omitted, the endpoint SHALL behave as before
(stateless). For every persisted agent reply, `sources_json` SHALL retain the
complete stable
`SessionEvidenceEnvelope(schema_version="1.0", sources, evidence)`, rather
than only the node-source list. This change consumes that contract from
`add-ontology-grounded-agent`; it does not define another evidence schema.

#### Scenario: Chat with session_id persists messages
- **WHEN** `POST /agent/chat` is called with a valid `session_id`
- **THEN** the user message and agent reply are appended to that session's
  history and retrievable via `GET /agent/sessions/{id}/messages`

#### Scenario: Chat without session_id remains stateless
- **WHEN** `POST /agent/chat` is called without a `session_id`
- **THEN** the response is returned and no messages are persisted server-side

#### Scenario: New session creation
- **WHEN** `POST /agent/sessions` is called
- **THEN** a new session record is created and its `session_id` is returned

#### Scenario: Session history retrieval
- **WHEN** `GET /agent/sessions/{id}/messages` is called for a session with
  prior exchanges
- **THEN** the full ordered message list is returned
- **AND** each agent reply retains its complete versioned
  `SessionEvidenceEnvelope`, including both `sources` and `evidence`

#### Scenario: Persisted reply retains semantic evidence
- **WHEN** an agent reply contains node sources and typed semantic evidence
  while a `session_id` is provided
- **THEN** persistence retains
  `SessionEvidenceEnvelope(schema_version="1.0", sources, evidence)` for
  that reply
- **AND** it does not discard paths or typed evidence by retaining only
  `sources`

### Requirement: Frontend Agent Session Continuity

The React agent chat UI SHALL persist the active `session_id` in
`localStorage`. On mount, the UI SHALL restore the `session_id` and fetch
the session's message history from `GET /agent/sessions/{id}/messages`,
re-populating the chat display. If no stored session exists, the UI SHALL
create one via `POST /agent/sessions` on first message send.

#### Scenario: Conversation survives page reload
- **WHEN** a user has an active agent session and reloads the page
- **THEN** the chat history is restored from the server and the same
  `session_id` is reused for subsequent messages

#### Scenario: First message creates session automatically
- **WHEN** a user sends their first message and no `session_id` exists in
  localStorage
- **THEN** a new session is created and the `session_id` is stored before
  the chat request is sent
