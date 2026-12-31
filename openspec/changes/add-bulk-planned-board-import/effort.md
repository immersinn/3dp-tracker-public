# Level of Effort: Bulk Planned Board Import

## Estimated

**T-shirt size:** Large
**Estimated time:** 4–7 engineering days after the blocker clears

### Basis for estimate

- **Scope:** New constrained scanner mode, preview/commit API, transactional
  graph mutation, idempotency persistence, scan-root security, ProjectDetail
  editor, API client, tests, and documentation.
- **Dependencies/architecture:** Must reconcile `add-gcode-path-tracking`;
  must preserve canonical `EXPORTED_TO`, `TARGETS`, `REQUIRES_BOARD`, and
  lifecycle completion behavior. A durable idempotency record may require a
  coordinated persistence migration, although no schema files are authored by
  this proposal.
- **Sequencing:** Reconciliation and contract design precede scanner/API work;
  backend transaction/security work precedes the UI commit flow; tests and
  documentation follow the stabilized contracts. Scanner and UI contract
  preparation can proceed in parallel after the blocker is resolved.

## Actual

_Fill in continually as each top-level `tasks.md` section is completed._

| Section | Task(s) | Estimate | Work time | Effort vs. estimate | Token/tool usage (if observable) | Notes |
|---|---|---|---|---|---|---|
| 0. Start | 0.1–0.3 | Blocker gate | — | — | — | Blocked on `add-gcode-path-tracking` reconciliation/delivery |
| 1. Contract and architecture | 1.1–1.4 | 0.5–1 day | — | — | — | |
| 2. Secure constrained discovery | 2.1–2.4 | 0.5–1 day | — | — | — | |
| 3. Atomic backend operation | 3.1–3.7 | 1.5–2.5 days | — | — | — | |
| 4. Preview and confirm UX | 4.1–4.8 | 1–1.5 days | — | — | — | |
| 5. Duplicate, provenance, and error handling | 5.1–5.5 | 0.5–1 day | — | — | — | |
| 6. Tests and documentation | 6.1–6.4 | 0.5–1 day | — | — | — | |
| 7. Delivery | 7.1–7.3 | 0.25–0.5 day | — | — | — | |
| **Total actual** | | **4–7 days** | **—** | **—** | **—** | |

**Variance vs. estimate:** _TBD_
**Root cause (if variance > ~25%):** _TBD_
