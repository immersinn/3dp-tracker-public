# Level of Effort: Lineage Graph UX

## Estimated

**T-shirt size:** Medium
**Estimated time:** ~8–13 hours

### Basis for estimate

- **Scope:** One existing frontend capability across the API client, Lineage,
  Project Detail, and Print Log pages, the shared graph component, layout
  helpers, and focused Vitest coverage.
- **Dependencies/architecture:** No new dependencies, backend work, schema
  migration, or API changes. The main complexity is preserving mutable React
  Flow positions across asynchronous expansion results.
- **Sequencing:** Complete-inventory and selector work is independent. The
  expansion callback must precede graph reconciliation; layout helpers can be
  developed and tested before component integration.

## Actual

_Fill in continually as each top-level `tasks.md` section is completed._

| Section | Task(s) | Estimate | Work time | Effort vs. estimate | Token/tool usage (if observable) | Notes |
|---|---|---|---|---|---|---|
| 0. Start | 0.1 | ~10 min | — | — | — | |
| 1. Complete, filter, and sort the root selector | 1.1–1.5 | ~2–3 hr | — | — | — | |
| 2. Add the expansion request contract | 2.1–2.3 | ~1–1.5 hr | — | — | — | |
| 3. Merge and position expanded graph data | 3.1–3.4 | ~2–3 hr | — | — | — | |
| 4. Add automated coverage | 4.1–4.3 | ~1.5–2.5 hr | — | — | — | |
| 5. Validate behavior | 5.1–5.3 | ~1–1.5 hr | — | — | — | |
| 6. Deliver | 6.1–6.2 | ~15–30 min | — | — | — | |
| **Total actual** | | **~8–13 hr** | **—** | **—** | **—** | |

**Variance vs. estimate:** _TBD_
**Root cause (if variance > ~25%):** _TBD_
