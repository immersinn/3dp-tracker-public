---
status: stub
change-id: add-agent-session-memory
depends-on:
  - add-lineage-agent-chat
  - add-ontology-grounded-agent
---

# Change: Add Agent Session Memory

## Why

The first-pass agent (`add-lineage-agent-chat`) is stateless — conversation
history is held in browser state and re-sent on every request. This works for
single-tab use but means history is lost on reload, cannot be resumed across
devices, and provides no signal for future personalization or debugging.

Session memory enables: resuming a conversation after a page reload, reviewing
past queries for debugging agent answers, and (later) building user-specific
context into the agent's reasoning.

## What Changes (stub — not yet detailed)

- New DB table: `agent_sessions` (id, created_at, updated_at)
- New DB table: `agent_messages` (id, session_id, role, content, sources_json,
  created_at). For agent replies, `sources_json` stores the complete stable
  `SessionEvidenceEnvelope(schema_version="1.0", sources, evidence)`, not
  only node sources.
- New endpoints:
  - `POST /agent/sessions` → create session, return `session_id`
  - `GET /agent/sessions/{id}/messages` → full history for a session
  - `POST /agent/chat` modified to accept optional `session_id`; persists
    messages server-side in addition to current stateless response
- Frontend: persist `session_id` in `localStorage`; restore history on mount

## Out of Scope (this change)

- Cross-user sessions / auth
- Session search or management UI
- Agent personalization / long-term user memory

## Dependencies

- `add-lineage-agent-chat` — must be complete before this is detailed or implemented
- `add-ontology-grounded-agent` — its stable
  `SessionEvidenceEnvelope(schema_version="1.0", sources, evidence)` contract
  must be available before session persistence is implemented. This
  documentation records the handoff only; it does not implement persistence.
