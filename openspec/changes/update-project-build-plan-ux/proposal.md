# Change: Project Build-Plan UX — Completion Filtering and Duration Analytics

## Why

The Build Plan section on the `Project` detail page (`ProjectDetail.tsx`)
renders every `BuildPart` and every `PlannedBoard` in one flat, always-expanded
list. On multi-part projects the completed work crowds out the boards that still
need attention, so a user cannot quickly answer the two questions that matter
during a build session:

1. **"What is left to do?"** — completed parts and boards are visually
   indistinguishable from pending ones, and there is no way to hide finished
   work.
2. **"How much more time will it take, and how much have I already spent?"** —
   the summary shows only board/part completion counts
   (`_project_build_plan` in `api.py`). It exposes no actual-time rollup from
   logged `Print` attempts and no remaining-time estimate for the boards still
   pending, even though the data (`Print.actual_time_s`,
   `GCodeFile.estimated_time_s`, filename-encoded durations) already exists in
   the graph.

This change formalizes the UX and analytics needed to make the Build Plan a
working "burndown + remaining effort" surface, delivered in two independently
shippable phases so the low-risk filtering work can land before the analytics
work.

## What Changes

### Phase 1 — Completion filtering and collapse (independently deliverable)

- Render each `BuildPart` as a collapsible card. **Incomplete** parts (at least
  one pending board, or zero boards) start **expanded**; **completed** parts
  (all boards complete and at least one board) start **collapsed**.
- Add a single **page-global "Hide completed" toggle** to the Build Plan
  header. It defaults to **showing all** work and is **not persisted** across
  reloads or navigation (ephemeral view state only).
- When "Hide completed" is on, completed parts and, within expanded incomplete
  parts, completed boards are hidden from view. Completion counts in the
  summary header continue to reflect **all** work regardless of the toggle.
- No backend, model, schema, or API changes in this phase. This phase is
  purely presentation-layer view state in `ProjectDetail.tsx`.

### Phase 2 — Duration analytics (depends on Phase 1 shipping first)

- Extend the backend build-plan summary (`_project_build_plan` and the
  `BuildPlan*Summary` models) with duration analytics, computed **server-side**
  to match the existing summary architecture (see `design.md` for rationale):
  - Add optional `PlannedBoardMeta.estimated_time_s` and expose an optional
    hours/minutes estimate input in the existing board-adder UI.
  - **Actual time**: sum `Print.actual_time_s` across **all** `Print` records
    linked to each `PlannedBoard` via `SATISFIES_PLAN`, including
    `success`, `fail`, and `partial` results, because every attempt represents
    real effort spent. Prints with a null `actual_time_s` contribute nothing to
    the numeric sum but are counted as "unknown".
  - **Remaining estimate**: computed **only for incomplete boards**, using the
    precedence `PlannedBoard.meta.estimated_time_s` > target
    `GCodeFile.estimated_time_s` metadata > parsed filename trailing duration.
    Completed boards contribute zero remaining time.
  - **Filename duration parsing**: a clearly delimited trailing `HhMm` form
    (e.g. `..._12h36m.gcode`) is parsed as the lowest-precedence estimate
    source. Ambiguous bare numbers are **not** guessed.
  - **Unknown handling**: boards whose remaining estimate cannot be resolved
    from any source are **excluded from the numeric remaining sum** and
    surfaced as an explicit **count** of boards with unknown estimates. The
    same treatment applies to attempts with unknown actual time.
  - Roll up actual time, remaining estimate, and unknown counts at the
    `BuildPart` and `Project` level.
- Render the new analytics on the Build Plan surface: per-part and
  project-level actual-time-spent and remaining-estimate figures, formatted in
  hours/minutes consistent with existing print-time display, plus an explicit
  indicator of how many boards have unknown estimates.

### Non-goals

- No change to burndown/completion semantics (a board still completes only on
  its first `SATISFIES_PLAN`-linked `Print` with `result = success` whose
  execution GCodeFile is the board target).
- No persistence of the "Hide completed" toggle or of per-part
  collapse/expand state.
- No changes to the file scanner's stored metadata, to schema definitions, or
  to `TODO.md`.
- No BOM / purchased-part modeling.

## Impact

- **Affected specs:**
  - `make-project-lifecycle` — build-plan completion filtering/collapse UX and
    duration-analytics rollup semantics (ADDED requirements).
  - `print-lineage` — build-plan summary API/data plumbing: new duration fields
    on the summary endpoint, actual-time rollup over `SATISFIES_PLAN`,
    remaining-estimate source resolution incl. filename parsing, and frontend
    rendering (ADDED requirements).
- **Affected code (implementation phase, not part of this proposal):**
  - `tools/print-lineage-ui/src/pages/ProjectDetail.tsx` (both phases)
  - `tools/print-lineage/src/lineage/api.py` (`_project_build_plan`, Phase 2)
  - `tools/print-lineage/src/lineage/models.py` (`PlannedBoardMeta` and
    `BuildPlan*Summary`, Phase 2)
  - A dedicated anchored filename-duration fallback informed by, but not
    reusing unchanged, `tools/print-lineage/src/lineage/scanner.py`'s
    unanchored `_FNAME_TIME` matcher (Phase 2)
  - Tests: `tools/print-lineage/tests/test_api.py`,
    `tools/print-lineage-ui/src/pages/ProjectDetail.test.tsx`
- **Delivery:** implementation must follow the worktree + push + PR-to-`dev`
  workflow (see `openspec-work`); Phase 1 and Phase 2 may ship as separate PRs.
