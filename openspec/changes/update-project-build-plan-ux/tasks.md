# Tasks: Project Build-Plan UX — Completion Filtering and Duration Analytics

## 0. Start
- [ ] 0.1 Check out change and mark as in progress

## 1. Phase 1 — Completion filtering and collapse (independently deliverable)
- [ ] 1.1 Add per-part collapse/expand view state in `ProjectDetail.tsx`,
      seeded from completion: incomplete parts (≥1 pending board OR 0 boards)
      start expanded; completed parts (≥1 board AND all boards complete) start
      collapsed.
- [ ] 1.2 Render each `BuildPart` as a collapsible card with a visible
      expand/collapse control and an accessible label reflecting state.
- [ ] 1.3 Add a page-global "Hide completed" toggle to the Build Plan header
      that defaults to OFF (show all) and is held in ephemeral component state
      only (no localStorage, no URL, no backend persistence).
- [ ] 1.4 When "Hide completed" is ON, hide completed parts entirely and hide
      completed boards within expanded incomplete parts; keep summary header
      counts reflecting all work regardless of toggle.
- [ ] 1.5 Ensure the toggle and collapse state reset on reload/navigation and
      recompute default expand/collapse whenever the build plan reloads.
- [ ] 1.6 Add/extend `ProjectDetail.test.tsx` cases for: default expand/collapse
      by completion, toggle default off, hiding completed parts and boards,
      counts unaffected by toggle, and non-persistence across remount.

## 2. Phase 2 — Duration analytics backend rollups
- [ ] 2.1 Add optional non-negative `estimated_time_s` to
      `PlannedBoardMeta`
- [ ] 2.2 Add optional hours/minutes estimate inputs to the Project Detail
      board-adder flow and submit `meta.estimated_time_s`
- [ ] 2.3 Extend `BuildPlanBoardSummary`, `BuildPlanPartSummary`, and
      `BuildPlanSummary` in `models.py` with duration fields: per-board
      `actual_time_s`, `remaining_estimate_s`, `remaining_estimate_source`,
      `estimate_unknown`, and per-part/project rollups
      (`actual_time_s`, `remaining_estimate_s`, `boards_unknown_estimate`,
      `attempts_unknown_actual`).
- [ ] 2.4 In `_project_build_plan` (`api.py`), sum `Print.actual_time_s` across
      ALL `SATISFIES_PLAN`-linked prints per board (success/fail/partial);
      exclude null `actual_time_s` from the sum and count them as unknown.
- [ ] 2.5 Compute per-incomplete-board remaining estimate using precedence
      `PlannedBoard.meta.estimated_time_s` > target
      `GCodeFile.meta.estimated_time_s` > parsed filename trailing `HhMm`;
      completed boards contribute 0 remaining.
- [ ] 2.6 Add a dedicated filename-duration helper that matches only a clearly
      delimited terminal `HhMm` segment before the extension; do not reuse the
      scanner's unanchored matcher unchanged or guess bare numbers.
- [ ] 2.7 Exclude unknown-estimate boards from the numeric remaining sum and
      surface an explicit `boards_unknown_estimate` count at part and project
      level; roll up actual time and remaining estimate to part and project.
- [ ] 2.8 Add model/API cases for explicit estimate validation and persistence,
      board-adder coverage for authoring the value, and `test_api.py` cases for
      actual sum across mixed results, null actual excluded and counted, each
      precedence tier, filename parse of `12h36m`, ambiguous filename yields
      unknown, completed board has 0 remaining, part/project rollups, and
      unknown counts

## 3. Phase 2 — Duration analytics frontend rendering
- [ ] 3.1 Extend the lifecycle API types in `lifecycle.ts` to include the new
      duration fields.
- [ ] 3.2 Render per-part and project-level actual-time-spent and
      remaining-estimate in the Build Plan surface, formatted in hours/minutes
      consistent with existing print-time display.
- [ ] 3.3 Show an explicit "N boards with unknown estimate" indicator wherever a
      remaining estimate is displayed; render `0` remaining distinctly from
      unknown.
- [ ] 3.4 Add `ProjectDetail.test.tsx` cases for analytics rendering, unknown
      indicator, and hours/minutes formatting.

## 4. Documentation
- [ ] 4.1 Update relevant docs/notes describing the Build Plan surface behavior
      (filtering/collapse and duration analytics), if such docs exist.

## 5. Validation and delivery
- [ ] 5.1 Run backend tests (`pytest`) and frontend tests (`vitest`) for the
      touched suites; run Ruff and lint on changed files.
- [ ] 5.2 `openspec validate update-project-build-plan-ux --strict --no-interactive`.
- [ ] 5.3 Deliver via worktree branch, push, and PR(s) to `dev` (Phase 1 and
      Phase 2 may be separate PRs).
