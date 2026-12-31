# Level of Effort: Project Build-Plan UX — Completion Filtering and Duration Analytics

## Estimated

**T-shirt size:** Medium
**Estimated time:** 1.5–3 days

### Basis for estimate

- **Scope:** Two capabilities (`make-project-lifecycle`, `print-lineage`) across
  the frontend `ProjectDetail.tsx` build-plan surface and the backend build-plan
  summary (`_project_build_plan` in `api.py`, `BuildPlan*Summary` in
  `models.py`). Phase 1 is frontend-only view state; Phase 2 adds backend
  duration rollups plus frontend rendering and uses a dedicated anchored
  filename-duration helper informed by, but not reusing unchanged, scanner.py.
- **Dependencies/architecture:** No new external dependencies, no schema change.
  Reuses existing `SATISFIES_PLAN`/`TARGETS` graph edges, `Print.actual_time_s`,
  and `GCodeFile.estimated_time_s`. Summary calculation stays server-side to
  match the existing single-endpoint architecture (see design.md).
- **Sequencing:** Phase 1 (filtering/collapse) is independently deliverable and
  must land before Phase 2. Within Phase 2, backend rollups (section 2) precede
  frontend rendering (section 3) because the UI consumes the new fields.

## Actual

_Fill in continually as each top-level `tasks.md` section is completed._

| Section | Task(s) | Estimate | Work time | Effort vs. estimate | Token/tool usage (if observable) | Notes |
|---|---|---|---|---|---|---|
| 0. Start | 0.1 | ~5m | — | — | — | |
| 1. Phase 1 filtering/collapse | 1.1–1.6 | ~0.5–1 day | — | — | — | |
| 2. Phase 2 backend rollups | 2.1–2.6 | ~0.5–1 day | — | — | — | |
| 3. Phase 2 frontend rendering | 3.1–3.4 | ~0.25–0.5 day | — | — | — | |
| 4. Documentation | 4.1 | ~15m | — | — | — | |
| 5. Validation and delivery | 5.1–5.3 | ~0.25 day | — | — | — | |
| **Total actual** | | 1.5–3 days | **—** | **—** | **—** | |

**Variance vs. estimate:** _TBD_
**Root cause (if variance > ~25%):** _TBD_
