## Context

The current repository already has a shipped `print-lineage` capability for
artifact provenance and actual print logging:

`CADFile -> SlicedFile (.3mf) -> GCodeFile -> Print`

It also has a deferred `add-make-project-lifecycle` stub intended to sit above
that lineage work. The immediate gap is not early research capture; it is
**build planning**:

- projects can have one or more printable parts,
- each part can require one or more ordered boards,
- each required board should burn down based on actual print outcomes.

This design keeps the first lifecycle slice tightly focused on build planning
and intentionally defers broader research/design/BOM concerns. To keep the
first implementation small and usable, v1 anchors build planning on the
existing `Project` detail experience in the shipped `print-lineage` app rather
than introducing a separate `MakeProject` UI.

Approved names for this slice:

- `BuildPart`
- `PlannedBoard`
- `REALIZED_BY`
- `REQUIRES_BOARD`
- `REFERENCES`
- `SATISFIES_PLAN`

## Model Correction (post-v1)

**This design was corrected after v1 shipped** (still on the same open,
unmerged PR #15 / unarchived change — no production data affected, no
migration needed). While preparing a UI walkthrough against a real sample
project, we confirmed the real-world relationship between `.3mf` and `.gcode`
files is not what v1 assumed:

- `.gcode` files are the actual per-plate, execution-ready files loaded on the
  printer — these are the real "boards". One physical printed plate = one
  `.gcode` file.
- `.3mf` files are **master slicer project files** that can (and routinely do)
  export **multiple** `.gcode` boards. A `.3mf` is not itself a printable
  board; it's the source project boards are sliced from. Confirmed against a
  real sample project directory: one `.3mf` master ("Module 1") exports 22
  separate `.gcode` boards.

v1's `PlannedBoard --TARGETS--> SlicedFile` therefore modeled board identity
around the wrong artifact (the multi-board master, not the individual
plate). The decision below replaces it. See "Decision: planned board identity
is `GCodeFile`-centric" and "Decision: `BuildPart` references `SlicedFile`
masters for context" for the corrected model.

**Explicitly deferred**: how the *standalone* (non-board-targeted) Print Log
flow should relate `GCodeFile` to its originating `SlicedFile` under this
corrected understanding is out of scope for this pass. No change to the
generic Print Log's data model in this revision.

## Goals / Non-Goals

- **Goals**
  - Model printable parts/components within a lifecycle project
  - Model ordered planned board entries for each printable part
  - Reuse existing `SlicedFile`, `GCodeFile`, and `Print` artifacts where
    possible instead of creating duplicate print records
  - Derive burndown from real print history
  - Keep planning relationships out of normal lineage traversal

- **Non-Goals**
  - BOM or purchased parts
  - Assembly workflows
  - Replacing the current free-form Print Log
  - Auto-generating the plan from a directory structure in v1

## Decisions

### Decision: planned board identity is `GCodeFile`-centric (supersedes v1's `SlicedFile`-centric decision)

Each planned board entry points at a specific `GCodeFile` (`.gcode`) plate —
the actual execution-ready file sliced from a `.3mf` master. This matches
reality: a `.3mf` master can export many `.gcode` boards, so "the board" must
be the individual plate, not the master project file.

**Why**
- `.gcode` is the real 1:1 printable-board artifact; `.3mf` is a multi-board
  master and cannot itself be "the board"
- Removes the ambiguity v1 pushed into print-log time (which `.gcode` export
  of a `.3mf` does this print satisfy?) by resolving it once, at planning time
- Confirmed via code: `create_edge`/`add_edge` perform no node-type/edge-type
  validation, so repointing `TARGETS` from `SlicedFile` to `GCodeFile` is a
  pure application-code change, no schema migration

**Alternative considered (this was v1's original decision)**
- Plan against `SlicedFile` directly. Rejected: doesn't match reality once a
  `.3mf` exports more than one `.gcode` — there would be no way to say which
  specific plate is required, and the existing `_gcode_options_for_sliced_file`
  disambiguation mechanism (needed to resolve this ambiguity at print-log time)
  becomes unnecessary once the board targets one exact `GCodeFile`; it is
  removed as dead code in this revision (no callers remain once
  `_project_build_plan()` and `_planned_board_log_context()` are updated).

### Decision: `BuildPart` references `SlicedFile` masters for context

A `BuildPart` gains a new, reference-only, many-to-many association to one or
more `SlicedFile` (`.3mf`) master files, via a new `BuildPart --REFERENCES-->
SlicedFile` edge. This is purely informational/planning context — it is NOT
individually completable and does NOT factor into burndown counts.

**Why**
- Users still think in terms of "which `.3mf` master(s) does this part come
  from" even though individual boards now target `.gcode` plates
  — e.g., a part may reference 2 `.3mf` masters (confirmed real case: "Spool
  Warehouse Upgrade" has 2 master files) before any boards have been sliced
  from either
- `REFERENCES` is a pre-existing `EdgeType` already excluded from lineage
  traversal (`graph.py`'s `_LINEAGE_EDGE_TYPES` set) — reusing it is a
  zero-risk choice, no lineage-graph pollution
- Keeping this reference-only (not completable) avoids conflating "attached a
  master file" with "printed a board", which would double-count completion

**Alternative considered**
- Derive the `.3mf`↔part relationship implicitly from the boards' `TARGETS`
  chain (`GCodeFile --EXPORTED_TO<-- SlicedFile`). Rejected: this only works
  once boards exist and gcodes have been sliced; it can't represent "we know
  the master file for this part, but haven't sliced any boards from it yet"
  (confirmed real cases: "Desiccant Box", "External Polydryer Mount" — `.3mf`
  masters exist, zero boards sliced so far).

### Decision: orphaned/missing board targets are not specially enforced

If a `PlannedBoard`'s target `GCodeFile` is later deleted, the board simply
renders with a null/missing target rather than blocking deletion or
triggering cascade repair.

**Why**
- No edge-type/node-type validation exists anywhere in the current graph
  layer; adding referential-integrity enforcement here would be new
  complexity not otherwise justified by scale or reported pain
- This is a pre-existing, general limitation of the graph store, not specific
  to this feature

**Alternative considered**
- Block deletion of any node with an incoming `TARGETS`/`REFERENCES` edge.
  Deferred: would require new general-purpose edge validation infrastructure,
  out of scope for this slice.

### Decision: repeated copies are separate planned board entries

A planned board entry represents **one required successful print**. If the same
`.gcode` board must be printed multiple times, this models that as multiple
planned board entries with separate sequence positions.

**Why**
- Keeps burndown counting simple and observable
- Avoids quantity/accounting edge cases in the first slice
- Makes “what remains” match the visible queue exactly

**Alternative considered**
- Single entry plus quantity field. Deferred until there is evidence that the
  extra complexity is necessary.

### Decision: board-targeted logging reuses the standard `Print` entity

Board-targeted logging is a prefilled entry path into the existing Print log
behavior, not a new print record type. It can pre-populate project/board
context, but it still creates the same `Print` node already used across the
application.

**Why**
- Prevents a split data model for actual print execution
- Preserves the existing generic Print Log flow
- Keeps current print-centric reporting valid

**Alternative considered**
- Dedicated “planned board print” record. Rejected because it would duplicate
  the meaning of `Print` and complicate reporting.

### Decision: completion is derived, not manually checked

A planned board is complete on the first linked `Print` with `result=success`.
`fail` and `partial` prints remain visible but do not satisfy the board.

**Why**
- Avoids conflicting manual-vs-history state
- Keeps burndown tied to actual execution

### Decision: planning relationships are non-derivation

The build-planning layer introduces relationships for lifecycle project ->
printable part -> planned board and planned board <-> print satisfaction:
`REALIZED_BY`, `REQUIRES_BOARD`, and `SATISFIES_PLAN`.
These are planning/execution relationships, not artifact derivation
relationships, and MUST be excluded from the current lineage traversal rules.

**Why**
- Preserves the meaning of the existing lineage graph
- Prevents project/plan structures from polluting artifact provenance views

**Alternative considered**
- Reusing `PART_OF`. Rejected because `PART_OF` already carries multiple
  meanings in the current system.

## Proposed Data Model Update

### Planning-side concepts

| Concept | Purpose | Notes |
|---|---|---|
| `Project` | build-planning anchor in v1 | existing print-lineage project detail hosts the plan |
| `BuildPart` | printable subassembly/part | groups the required board work for one part; may reference 1+ `SlicedFile` masters for context |
| `PlannedBoard` | one required board print | targets a specific `GCodeFile` (`.gcode`) plate |

### Existing execution-side concepts reused

| Concept | Purpose in this flow |
|---|---|
| `SlicedFile` | multi-board master (`.3mf`) referenced by a `BuildPart` for context; not itself printable |
| `GCodeFile` | execution-ready plate sliced from a `SlicedFile` master; the actual planned-board target |
| `Print` | actual print record |
| `FilamentSpool` | actual spool(s) consumed by the print |

### Relationship shape

| From | Relationship | To | Purpose |
|---|---|---|---|
| `BuildPart` | `REALIZED_BY` | `Project` | attach a planned printable part to its host project |
| `BuildPart` | `REQUIRES_BOARD` | `PlannedBoard` | define the ordered board queue for a part |
| `BuildPart` | `REFERENCES` | `SlicedFile` | attach 0+ master `.3mf` files to a part for context; non-completable, not counted in burndown |
| `PlannedBoard` | `TARGETS` | `GCodeFile` | tie the planned board to the specific `.gcode` plate required |
| `SlicedFile` | `EXPORTED_TO` (existing lineage) | `GCodeFile` | preserve the current export path |
| `GCodeFile` | `PRINTED_AS` | `Print` | preserve the current execution path |
| `Print` | `SATISFIES_PLAN` | `PlannedBoard` | let actual prints satisfy planned board work |
| `Print` | `USED_SPOOL` | `FilamentSpool` | preserve current actual filament tracking |

### Completion semantics

- one `PlannedBoard` entry == one required successful print
- if the same `.gcode` board must be printed twice, create two `PlannedBoard`
  entries
- first linked `Print(result=success)` completes that board entry
- `fail` and `partial` attempts remain visible but do not complete the board
- `BuildPart --REFERENCES--> SlicedFile` associations never complete and are
  excluded from all burndown counts (`total_boards`/`complete_boards` etc.)

## Proposed UI Shape

### Project detail / build-planning surface

The main new UX surface should be a **Build Plan** section on the relevant
project detail experience. It should answer:

- what parts exist,
- what boards are still pending for each part,
- what board is next,
- and where to log the next print.

Suggested layout:

```text
Project: Hydro Tower v1
Boards: 7 / 18 complete
Parts: 2 / 4 complete

Build Plan
--------------------------------------------------
[ BuildPart: Base ]        3 / 6 boards complete
  Masters: base_v2.3mf
  1. base-left_001.gcode   Pending   [Log print]
  2. base-right_001.gcode  Done      [View print]
  3. base-spacer_001.gcode Pending   [Log print]

[ BuildPart: Lid ]         4 / 5 boards complete
  Masters: lid_v1.3mf, lid_v1_alt.3mf
  1. lid-a_001.gcode       Done      [View print]
  2. lid-b_001.gcode       Pending   [Log print]
```

Key interactions:

- add/edit/remove `BuildPart`
- reference 0+ `SlicedFile` (`.3mf`) master files on a `BuildPart` for
  context (informational only, does not affect burndown)
- add ordered `PlannedBoard` entries to a part, each targeting a specific
  `GCodeFile` (`.gcode`)
- reorder boards within a part
- show per-board pending/complete status
- show the linked successful print when complete
- provide a prominent **Log print** action for pending boards

### Board-targeted print logging

This is a contextual entry path into the existing Print flow, not a new print
record type.

Visible-first fields:

- print date
- actual time
- filament spool(s)
- notes

Advanced/optional fields:

- result (`success` / `fail` / `partial`)
- printer

Recommended default:

- `result = success` for the quick completion path
- user can switch to `fail` or `partial` when logging an unsuccessful attempt
- the `.gcode` file is pre-filled from the `PlannedBoard`'s target and does
  not need a picker/override — the previous "gcode override when more than
  one export is possible" concern from v1 no longer applies now that a board
  targets exactly one `GCodeFile`

### Existing Print Log page

The generic Print Log remains available for ad-hoc logging and editing. At most,
it gains lightweight awareness of planned-board context; it does not become the
primary planning surface.

## Mermaid Diagrams

### New build-planning flow

```mermaid
sequenceDiagram
    actor User
    participant UI as Project Detail / Build Plan UI
    participant API as API / Planner
    participant Graph as Graph Store

    User->>UI: Open project build plan
    UI->>API: Load Project + BuildParts + PlannedBoards + progress
    API->>Graph: Query planning + lineage context
    Graph-->>API: Parts, boards, linked artifacts, progress
    API-->>UI: Build plan payload

    User->>UI: Add BuildPart
    UI->>API: Create BuildPart
    API->>Graph: Persist BuildPart
    Graph-->>API: BuildPart saved
    API-->>UI: Refresh part list

    User->>UI: Add PlannedBoard to BuildPart
    UI->>API: Create PlannedBoard(sequence, gcodeFile)
    API->>Graph: Persist PlannedBoard + REQUIRES_BOARD
    Graph-->>API: PlannedBoard saved
    API-->>UI: Refresh board queue

    User->>UI: Click "Log print" on pending board
    UI->>API: Request board-targeted print context
    API-->>UI: Prefilled print form context
    User->>UI: Submit standard Print
    UI->>API: Create Print + SATISFIES_PLAN link
    API->>Graph: Persist Print + planning/execution edges
    alt result = success
        API->>Graph: Mark PlannedBoard complete
    else result = fail or partial
        API->>Graph: Leave PlannedBoard pending
    end
    Graph-->>API: Updated completion state
    API-->>UI: Refresh burndown
```

### Existing Print Log flow with planning branch

```mermaid
sequenceDiagram
    actor User
    participant UI as Print Log UI
    participant API as API
    participant Graph as Graph Store

    User->>UI: Open Print Log
    UI->>API: Load projects, gcodes, spools, prints
    API->>Graph: Query existing print-log data
    Graph-->>API: Data
    API-->>UI: Print Log page

    alt launched from PlannedBoard context
        UI->>API: Load board/project/gcode context
        API-->>UI: Prefill contextual print form
    else generic ad-hoc logging
        UI-->>User: Show standard form
    end

    User->>UI: Submit Print form
    UI->>API: Create or update standard Print
    API->>Graph: Persist Print + existing edges

    alt linked PlannedBoard exists
        API->>Graph: Create SATISFIES_PLAN link
        alt result = success
            API->>Graph: Complete PlannedBoard
        else result = fail or partial
            API->>Graph: Keep PlannedBoard pending
        end
    else no PlannedBoard link
        API-->>Graph: No planning update
    end

    Graph-->>API: Saved state
    API-->>UI: Refresh print list and burndown when applicable
```

## Risks / Trade-offs

- **Risk:** lifecycle and print-lineage scopes blur together
  **Mitigation:** keep this proposal build-phase-only and explicitly defer
  research/design/BOM concerns.

- **Risk:** naming new node/edge types poorly could create long-term confusion
  **Mitigation:** use the proposal phase to lock names before implementation and
  validate them against existing graph semantics.

- **Risk:** the UI could feel like two print logs if the board-targeted flow is
  over-specialized
  **Mitigation:** specify it as a contextual entry path into the same `Print`
  creation/editing flow.

## Test Coverage Status

Coverage below describes the final implementation: each `PlannedBoard`
targets one `GCodeFile`, while a `BuildPart` may reference `SlicedFile`
masters for planning context. The cited backend and frontend tests exercise
that current contract.

### Backend: Complete ✅

Full end-to-end workflow coverage in `tools/print-lineage/tests/test_api.py`:

- **Complete workflow test** (`test_project_build_plan_summary`):
  - Creates: Project → BuildPart → PlannedBoard → GCodeFile → Print, plus a
    `BuildPart --REFERENCES--> SlicedFile` master reference
  - Links all entities with correct edge types (`REALIZED_BY`, `REQUIRES_BOARD`,
    `TARGETS`, `REFERENCES`, `SATISFIES_PLAN`)
  - Verifies build-plan API returns correct burndown counts and nested data

- **Repeated copies test** (`test_project_build_plan_repeated_copies_need_separate_successes`):
  - Two PlannedBoards targeting the same GCodeFile
  - Verifies each board requires a separate successful print for completion
  - Confirms burndown correctly shows 1/2 complete

- **Log context test** (`test_planned_board_log_context_prefills_project_and_gcode`):
  - Verifies `/planned-boards/{id}/log-context` endpoint
  - Returns correct project, part, and gcode prefill data

- **404 handling tests** (`test_project_build_plan_404s_for_missing_project`,
  `test_planned_board_log_context_404s_for_missing_board`):
  - Verifies both endpoints return `404` (not a `500`) when the referenced
    project/board does not exist

- **Deterministic completion ordering test**
  (`test_project_build_plan_completion_uses_created_at_not_meta_date`):
  - Verifies the "first successful print" is chosen by `created_at` order,
    not by the user-editable `meta.date` field

Planning edge exclusion from lineage traversal is tested in
`tools/print-lineage/tests/test_graph.py:test_planning_edges_excluded_from_lineage`.

### Frontend: Complete ✅

Tested in `tools/print-lineage-ui/src/pages/` and
`tools/print-lineage-ui/src/components/`:

- ✅ Build plan rendering with burndown summary (`ProjectDetail.test.tsx`)
- ✅ Create BuildPart workflow (`ProjectDetail.test.tsx`)
- ✅ Add planned board to a part, targeting `GCodeFile` via browse/register
  (`ProjectDetail.test.tsx`)
- ✅ Reference/remove 3mf masters (`SlicedFile` via `REFERENCES`) on a part
  (`ProjectDetail.test.tsx`)
- ✅ Reorder planned boards (`ProjectDetail.test.tsx`)
- ✅ Delete planned board (`ProjectDetail.test.tsx`)
- ✅ Planned-board context prefill display (`PrintLog.test.tsx`)
- ✅ `SATISFIES_PLAN` edge creation when logging a print from planned-board
  context (`PrintLog.test.tsx`)
- ✅ Planned-board badge display on existing prints in the print list
  (`PrintLog.test.tsx`)
- ✅ Shared `FileBrowseField` browse/match/register/error states, tested
  directly (`FileBrowseField.test.tsx`)

All previously identified frontend gaps have been closed with targeted unit
tests following existing test file conventions.

A rubber-duck review of this PR also identified a real async race condition:
the planned-board context effect in `PrintLog.tsx` fetches
`getPlannedBoardLogContext(...)` when `?plannedBoardId=...` is present, but
if a user clicks "Edit" on an existing print (synchronously setting
`editingId`) while that fetch is still in flight, the stale promise's
resolution could clobber the in-progress edit state once it settled. This
was fixed by tracking `editingId` in a ref alongside the effect's existing
`cancelled` cleanup flag, and is covered by a regression test
(`does not clobber an in-progress print edit when a stale planned-board
fetch resolves late`) that was verified to fail against the pre-fix code
and pass against the fix.

### Integration E2E: Missing ❌

No UI-driven end-to-end test (e.g. Playwright/Cypress) covering the full user
workflow in a real browser:

1. Create project via UI
2. Add part via UI
3. Add planned board via UI
4. Navigate to print log via "Log print" link
5. Submit print and create `SATISFIES_PLAN` edge
6. Return to project detail
7. Verify burndown updated to show board complete

This workflow is fully covered piecewise by backend integration tests (API
level) and frontend unit tests (component level), but there is no single
test that exercises the whole path through a rendered browser session. This
is accepted as a deferred, non-blocking gap for v1; introducing an E2E test
framework is a separate effort or a follow-up change.

### Risk Assessment

**Low risk:** Core backend logic is fully tested, including error handling
(404s) and deterministic completion ordering. The planning graph operations,
burndown computation, log-context prefill, and edge semantics are all
validated at the API level with comprehensive assertions.

**Low risk:** Frontend board management actions (add/reorder/delete) and the
planned-board print-logging integration (`SATISFIES_PLAN` edge creation,
badge display) now have explicit unit test coverage.

**Recommendation:** The implementation is production-ready. All backend
business logic and frontend UI interactions identified in the original test
coverage review are now tested. The remaining gap (full browser-based E2E) is
non-blocking and can be addressed later if/when an E2E framework is adopted
for this repository.

## Migration Plan

1. Add the new lifecycle/build-planning proposal deltas.
2. Add the print-lineage integration deltas.
3. Implement new node/relationship handling on the existing `Project` detail
   surface without changing existing `Print`
   semantics.
4. Keep existing prints and projects working unchanged.

## Open Questions

- A separate `MakeProject` container and UI remain deferred beyond v1.
