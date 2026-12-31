# Level of Effort: Correct Print-Lineage Provenance Contracts and Backfill

## Estimated

**T-shirt size:** Large
**Estimated time:** ~38–58 hours, including post-review hardening

### Basis for estimate

- **Scope:** Breaking API/model/database/graph/frontend/planning contract
  corrections, conservative offline migration, focused tests, active change
  artifacts, and operator documentation.
- **Risk:** Persisted graph data requires conservative structural proof,
  source-cardinality enforcement, atomic planning writes, and rollback safety.
- **Dependencies:** The existing backup, lock, dry-run, and transaction
  mechanisms remain in place while all contract layers align to the approved
  topology.
- **Post-review hardening:** Atomic existing-Print execution updates,
  result-sensitive UI behavior, cache synchronization, inventory pagination,
  and focused failure-preservation coverage.

## Actual

The completed rows record the cross-layer correction and post-review hardening.
Work time was not contemporaneously captured, so no duration is inferred.

| Section | Task(s) | Estimate | Work time | Effort vs. estimate | Token/tool usage (if observable) | Notes |
|---|---|---|---|---|---|---|
| 0. Start | 0.1 | ~10 min | Previously completed | — | Not observable | Existing change branch remains in use. |
| 1. Correct approved execution and planning contracts | 1.1–1.4 | ~14–20 hr | Completed; time not recorded | Not measured | Not observable | Backend/API/model/database/graph, frontend/planning, and focused coverage were delivered and validated before the follow-up. |
| 2. Retain valid migration safety foundation | 2.1 | ~30 min | Previously completed | — | Not observable | Read-only dry run, lock, backup, transaction, rollback, and idempotency remain valid. |
| 3. Remediate approved provenance topology | 3.1–3.6 | ~13–19 hr | Completed; time not recorded | Not measured | Not observable | Additive source-edge backfill, conflict preservation, and corrected documentation/specification verified by focused checks. |
| 4. Post-review hardening | 4.1–4.8 | ~6–10 hr | Completed; time not recorded | Not measured | Not observable | Atomic result/GCode update, result-sensitive UI, source/cache/lifecycle safety, pagination, and final independent review completed. |
| **Total actual** | | **~38–58 hr estimated** | **Completed; time not recorded** | **Not measured** | **Not observable** | Final backend/frontend checks, strict specs, and disposable migration rehearsal passed. |

**Variance vs. estimate:** Not measured because work time was not captured
contemporaneously.
