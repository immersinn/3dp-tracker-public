---
status: stub
change-id: add-agent-session-memory
---

# Tasks: Add Agent Session Memory

> Stub — not ready for implementation. Detail this change after
> `add-lineage-agent-chat` is delivered and in use, and implement persistence
> only after `add-ontology-grounded-agent` has delivered the stable
> `SessionEvidenceEnvelope(schema_version="1.0", sources, evidence)` contract.

## 0. Evidence-contract coordination

- [x] 0.1 Document that every persisted agent reply retains its complete,
  versioned `SessionEvidenceEnvelope`, including both `sources` and
  `evidence`; persistence MUST NOT retain only node sources.

- [ ] Detail proposal (schema, endpoint contract, frontend flow)
- [ ] DB migration for agent_sessions + agent_messages tables
- [ ] Backend: session create/read endpoints
- [ ] Backend: modify POST /agent/chat to persist messages when session_id provided
- [ ] Frontend: localStorage session_id persistence + history restore on mount
- [ ] Tests
