# Level of Effort: Tag Input UX

## Estimated

**T-shirt size:** Medium
**Estimated time:** ~8–14 hours (including automated tests and workflow-skill
remediation)

### Basis for estimate

- **Scope:** One product capability (`print-lineage`) plus directly related
  OpenSpec workflow-skill corrections discovered during planning.
- **Backend:** One storage-accurate database helper, one FastAPI endpoint, and
  one frontend client function. No schema migration.
- **Frontend:** One shared accessible component plus create/edit page wiring.
- **Behavior:** Five commit paths, autocomplete ordering/blur interaction,
  canonical suggestion casing, duplicate prevention, removal, and pill colors.
- **Tests:** Component unit tests, two page integration flows, database/API
  tests, a real-uvicorn update round trip, and Docker Compose UAT.
- **Dependencies:** No new Python or npm packages.
- **Parallelization:** After spec reconciliation, skill remediation, backend,
  and component work touch separate files and can proceed concurrently.

## Actual

_Fill in continually as each top-level `tasks.md` section is completed._

| Section | Task(s) | Estimate | Work time | Effort vs. estimate | Token/tool usage (if observable) | Notes |
|---|---|---|---|---|---|---|
| 0. Start | 0.1 | ~5 min | ~5 min | As estimated | Not separately observable | Reused existing worktree, branch, and draft PR #17. |
| 1. Backend: tags endpoint | 1.1–1.3 | ~1–2 hr | ~2 min | Under | Not separately observable | Implemented in an independent fleet workstream. |
| 2. TagInput component | 2.1–2.3 | ~2–3 hr | ~7 min | Under | Not separately observable | Fleet implementation plus keyboard-accessibility review remediation. |
| 3. Projects create form | 3.1–3.3 | ~1–1.5 hr | ~5 min | Under | Not separately observable | Integrated catalog loading and exact array submission. |
| 4. ProjectDetail edit form | 4.1–4.3 | ~1–2 hr | ~7 min | Under | Not separately observable | Integrated edit state, persistence, reload, and strengthened test evidence. |
| 5. Component/page tests | 5.1–5.3 | ~1.5–2.5 hr | ~8 min | Under | Not separately observable | 28 targeted tag/component/page tests passed after review fixes. |
| 6. Backend/live API tests | 6.1–6.3 | ~1–2 hr | ~3 min | Under | Not separately observable | Database, TestClient, and real-uvicorn update round trip passed. |
| 7. Skill consistency | 7.1–7.4 | ~1–2 hr | ~3 min | Under | Not separately observable | Fleet second pass also resolved all three Copilot PR comments. |
| 8. Validate and deliver | 8.1–8.5 | ~1–1.5 hr | ~10 min | Under | Not separately observable | Full gates, Docker UAT, review remediation, commit, push, and PR update completed. |
| **Total actual** | | **~8–14 hr** | **~20 min wall-clock** | **~96–98% under** | **Not observable** | Section times overlap because independent work ran concurrently. |

**Variance vs. estimate:** ~96–98% under the original human-work estimate.
**Root cause (if variance > ~25%):** Independent backend, component, and skill
work ran concurrently through fleet sub-agents; existing Vitest, FastAPI, and
live-uvicorn test infrastructure avoided tooling setup. Actual values are
approximate wall-clock observations rather than additive labor hours.
