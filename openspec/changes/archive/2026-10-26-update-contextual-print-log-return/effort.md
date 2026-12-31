# Level of Effort: Contextual Print Log Return

## Estimated

**T-shirt size:** Small
**Estimated time:** 3-5 hours

### Basis for estimate

- **Scope:** One frontend page and its routed Vitest coverage.
- **Dependencies/architecture:** Uses existing PlannedBoard context and React
  Router navigation; no backend or persistence changes.
- **Sequencing:** Preserve resolved context, add success-only navigation, then
  cover contextual, failure, generic, edit, and missing-context branches.

## Actual

_Fill in continually as each top-level `tasks.md` section is completed._

| Section | Task(s) | Estimate | Work time | Effort vs. estimate | Token/tool usage (if observable) | Notes |
|---|---|---|---|---|---|---|
| 0. Start | 0.1 | 10 min | 5 min | Under estimate | Not observable | Confirmed the isolated worktree and branch before starting. |
| 1. Preserve contextual navigation state | 1.1-1.2 | 30-60 min | 10 min | Under estimate | Not observable | Used only the resolved PlannedBoard context project ID; null remains no target. |
| 2. Add post-create navigation | 2.1-2.2 | 45-75 min | 10 min | Under estimate | Not observable | Navigates after awaited create mutations; edits, failures, and generic creates retain current behavior. |
| 3. Add automated coverage | 3.1-3.3 | 1.5-2 hr | 15 min | Under estimate | Not observable | Added routed success, failure, generic, edit, and missing-context coverage; focused Vitest passed. |
| 4. Validate | 4.1-4.2 | 30-45 min | 10 min | Under estimate | Not observable | Focused Vitest, type-check, lint, touched-file format check, and strict OpenSpec validation passed. Full format check reports 11 pre-existing unrelated files. |
| 5. Deliver | 5.1-5.2 | 15-30 min | 10 min | Under estimate | Not observable | Committed, pushed, and opened draft PR #40 to `dev`. |
| **Total actual** | | **3-5 hr** | **1 hr** | **Under estimate** | **Not observable** | |

**Variance vs. estimate:** Under estimate.
**Root cause (if variance > ~25%):** Not applicable.
