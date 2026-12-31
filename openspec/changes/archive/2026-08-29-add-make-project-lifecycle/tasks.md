# Tasks: add-make-project-lifecycle

## 0. Start

- [x] 0.1 Check out change and mark as in progress

## 1. Spec and design

- [x] 1.1 Finalize `design.md` for build-phase printable parts, planned board
  identity, repeated-copy handling, and non-derivation planning relationships
- [x] 1.2 Update lifecycle spec deltas for printable parts, ordered planned
  boards, and burndown behavior
- [x] 1.3 Add print-lineage spec deltas for board-targeted print logging using
  the existing `Print` entity

## 2. Backend data model and traversal rules

- [x] 2.1 Add the required lifecycle/build planning node and relationship types
  (or equivalent persisted structures) for printable parts and planned boards
- [x] 2.2 Persist explicit per-part board order and model repeated copies as
  separate planned board entries
- [x] 2.3 Link board-targeted print logs back to planned board entries while
  preserving the current generic print-log path
- [x] 2.4 Exclude planning relationships from existing lineage traversal and
  lineage graph responses

## 3. API and UI flows

- [x] 3.1 Add API support for creating, listing, ordering, and summarizing
  printable parts and planned boards
- [x] 3.2 Add project/build UI for managing printable parts and their ordered
  planned boards
- [x] 3.3 Add burndown indicators for board, part, and project completion
- [x] 3.4 Add a board-targeted print logging path that pre-fills context but
  creates the standard `Print` record

## 4. Validation

- [x] 4.1 Add/update tests for ordered boards, repeated copies, successful-print
  completion, non-completing fail/partial results, and lineage exclusion
- [x] 4.2 Validate `add-make-project-lifecycle` with
  `openspec validate add-make-project-lifecycle --strict --no-interactive`

## 5. Post-v1 model correction: board targeting fix (addendum)

> Added after v1 shipped (PR #15, still open/unmerged) once a real sample
> project directory revealed the actual `.3mf`/`.gcode` relationship:
> `.3mf` is a multi-board master file, `.gcode` is the individual
> execution-ready plate. `PlannedBoard` should target `GCodeFile` (the real
> per-plate print file), not `SlicedFile`. `BuildPart` gains a separate,
> reference-only association to 1+ `SlicedFile` master files for context.
> Playwright E2E infrastructure/tests are explicitly deferred to a follow-up
> change (see `design.md` scope-split note) and are not part of this section.

- [x] 5.1 Update spec deltas (`make-project-lifecycle`, `print-lineage`) so
  `PlannedBoard` targets `GCodeFile` and `BuildPart` references `SlicedFile`
  master(s) via `REFERENCES` (done in this pass — see
  `specs/make-project-lifecycle/spec.md`, `specs/print-lineage/spec.md`)
- [x] 5.2 Update backend (`api.py`) build-plan and planned-board-context
  resolution to walk `TARGETS -> GCodeFile` and list `REFERENCES ->
  SlicedFile` masters per part; remove the now-dead
  `_gcode_options_for_sliced_file()` disambiguation helper and its
  `gcode_options`/`default_gcode_id` response fields
- [x] 5.3 Update existing backend tests that create
  `PlannedBoard --TARGETS--> SlicedFile` edges to target `GCodeFile` instead;
  add tests for `BuildPart --REFERENCES--> SlicedFile` (single master,
  multiple masters, master with no boards yet)
- [x] 5.4 Add a shared `useFileBrowseRegister` hook + `FileBrowseField`
  component (extracted from `PrintLog.tsx`'s existing GCode browse/register
  UX) and refactor `PrintLog.tsx` to use it; narrow `PrintLog.tsx`'s file
  input `accept` from `.gcode,.3mf` to `.gcode` (it only ever registers
  `GCodeFile` nodes — the `.3mf` option was a latent bug)
- [x] 5.5 Update `ProjectDetail.tsx`'s board-add form to target `GCodeFile`
  via the shared browse/register component (`accept=".gcode"`)
- [x] 5.6 Add a new `BuildPart`-level "reference 3mf masters" UI using the
  same shared component (`accept=".3mf"`, registers `SlicedFile`, links via
  `REFERENCES`)
- [x] 5.7 Add/update frontend and backend tests for the above (including new
  browse/register coverage, which currently has zero tests) covering:
  case-insensitive filename match, reselect-same-file reset, failure toast,
  double-click register guard, and part-switch state bleed across
  `ProjectDetail`'s board-add form
- [x] 5.8 Create `walkthrough.md` — general manual UI walkthrough doc
- [x] 5.9 Update `sample-project-test.md` with the corrected mapping/diagram
  (done in this pass)
- [x] 5.10 Re-validate with
  `openspec validate add-make-project-lifecycle --strict --no-interactive`
## 6. PR feedback remediation

- [x] 6.1 Enforce planning-edge cardinality, sequence, and target invariants;
  atomically swap board order; and require an explicit Project build-plan
  cascade override
- [x] 6.2 Repair containerized UI test/lint/build configuration and run the
  frontend test suite in CI
- [x] 6.3 Raise backend and frontend lifecycle coverage to the 95% quality gate
  documented in `review.md`
