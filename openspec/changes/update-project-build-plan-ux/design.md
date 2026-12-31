## Context

The Build Plan on the `Project` detail page is currently a flat, always-expanded
list rendered from a single backend summary. The server computes the entire
`BuildPlanSummary` (parts, boards, completion rollups) in `_project_build_plan`
(`tools/print-lineage/src/lineage/api.py`) and returns it from
`GET /projects/{project_id}/build-plan`. The frontend
(`tools/print-lineage-ui/src/pages/ProjectDetail.tsx`) is a pure renderer of
that payload plus local form state.

This change adds (1) completion-based filtering/collapse and (2) duration
analytics. The main design decision is **where the duration summary is
calculated**. User intake was unavailable, so the autonomous defaults stated in
the task drive the behavioral decisions; this document records the architectural
rationale.

## Goals / Non-Goals

- **Goals**
  - Make pending work visually dominant via default collapse of completed parts
    and an optional page-global "Hide completed" toggle.
  - Surface actual time spent and remaining estimated time on the build-plan
    surface, with explicit handling of unknown estimates.
  - Keep Phase 1 (filtering/collapse) independently shippable before Phase 2.
- **Non-Goals**
  - Changing burndown/completion semantics.
  - Persisting view state (toggle or collapse).
  - Changing scanner-stored metadata or `TODO.md`.

## Decisions

### Decision: Duration summary is computed backend-side

The actual-time rollup and remaining-estimate computation are added to the
existing server-side `_project_build_plan` and returned as new fields on the
`BuildPlan*Summary` models.

**Rationale (based on existing build-plan summary architecture):**

- **Single source of truth.** Completion rollups (`complete_boards`,
  `complete_parts`) are already computed server-side and returned in one
  payload. Duration rollups are the same class of aggregate over the same graph
  edges; splitting them across tiers would fragment the summary contract.
- **Data locality / graph traversal.** The computation walks `SATISFIES_PLAN`
  (Print→board), `TARGETS` (board→GCodeFile), and reads `Print.actual_time_s`
  and `GCodeFile.estimated_time_s`. The backend already performs exactly these
  traversals in `_project_build_plan` (it already calls
  `_successful_prints_for_board` and resolves the target GCodeFile per board).
  Reusing that pass avoids N extra client round-trips or re-walking edges in TS.
- **Backend filename fallback.** Scanner ingestion commonly stores a
  filename-derived duration in `GCodeFile.meta.estimated_time_s`, so the
  filename tier is reached only for legacy or manually created GCodeFiles
  without that metadata. `scanner._FNAME_TIME` is unanchored; the build-plan
  fallback therefore uses a dedicated end-anchored helper that accepts only a
  clearly delimited terminal `HhMm` segment before the extension.
- **Thin frontend.** `ProjectDetail.tsx` is already a renderer of the summary;
  keeping analytics server-side preserves that separation and keeps the UI
  logic focused on presentation and ephemeral view state.

**Alternatives considered:**

- *Frontend calculation from raw nodes/edges.* Rejected: the frontend does not
  currently fetch per-board Print records or GCode metadata for this view, so it
  would require new endpoints or over-fetching, plus a second copy of the
  precedence and filename-parsing rules.
- *Separate analytics endpoint.* Rejected for now: adds a second round-trip and
  a parallel contract for data that naturally belongs on the existing summary.

### Decision: Filtering/collapse is frontend-only ephemeral state

The "Hide completed" toggle and per-part collapse/expand are pure view state in
`ProjectDetail.tsx`. Defaults are derived from the completion data already in the
summary. Per the stated defaults, nothing is persisted.

**Rationale:** Presentation preferences that reset per session need no backend,
schema, or contract change, which is exactly why Phase 1 can ship independently
and with minimal risk ahead of Phase 2.

### Decision: Actual-time rollup includes all attempts

Actual time sums `Print.actual_time_s` across all `SATISFIES_PLAN`-linked prints
(success/fail/partial). **Rationale:** every attempt is real effort; failures and
partials still consumed printer time. This is orthogonal to completion, which
still requires a successful target print.

### Decision: Unknown estimates are excluded from sums and counted explicitly

Boards whose remaining estimate cannot be resolved from any precedence source
are excluded from the numeric remaining sum and reported as an explicit count;
attempts with null `actual_time_s` are likewise excluded from the actual sum and
counted. **Rationale:** silently treating unknown as `0` would understate
remaining effort and mislead the user; an explicit count is honest and
actionable.

### Decision: Remaining-estimate precedence

For each **incomplete** board: `PlannedBoard.meta.estimated_time_s` > target
`GCodeFile.meta.estimated_time_s` > parsed filename trailing `HhMm`.
Completed boards contribute `0`. **Rationale:** an author-provided estimate is
most authoritative; slicer-populated metadata is next; a filename-encoded
duration is a best-effort fallback. Ambiguous bare numbers are not guessed to
avoid false precision.

## Risks / Trade-offs

- **Risk:** Filename parsing false positives. → Mitigation: match only a clearly
  delimited trailing `HhMm` form; return unknown otherwise.
- **Risk:** Larger summary payload / extra per-board Print traversal cost. →
  Mitigation: the endpoint already traverses per-board prints for completion;
  the added cost is bounded by attempts already being walked.
- **Trade-off:** Backend-side calc couples analytics to the summary endpoint,
  but that matches the existing pattern and keeps one contract.

## Migration Plan

No database migration. `PlannedBoardMeta.estimated_time_s` is optional and
stored in the existing JSON metadata blob. New summary fields are additive and
optional-tolerant on the frontend. Phase 1 ships with no backend change.
Phase 2 adds the metadata field and `BuildPlan*Summary` fields; existing
records and clients continue to work. Rollback removes the new inputs and
fields without rewriting existing metadata.

## Open Questions

- None blocking. The autonomous defaults resolve prior intake gaps; a future
  change may add optional persistence of the "Hide completed" preference if
  users request it.
