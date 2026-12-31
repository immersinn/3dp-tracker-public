## Why

Long slicer-generated PlannedBoard labels can overflow the Project Detail build
plan, obscuring status and actions. The existing board content needs to remain
readable at supported viewport widths.

## Observed Behavior

Long planned-board labels on the Project Detail build plan remain a single
unbroken text run inside a flex row. The label can consume the available width,
push the status and action controls out of alignment, or overflow the board
card instead of wrapping within its content column.

## Expected Behavior

Planned-board labels SHALL wrap within the board card while the sequence,
completion badge, and action controls remain readable and usable at supported
viewport widths.

## Reproduction

1. Open a Project Detail page whose build plan contains a PlannedBoard with a
   long GCode-derived label, such as a slicer-generated filename containing
   material, profile, and duration segments.
2. View the board row at a constrained desktop or mobile width.
3. Observe that the label span has no break or shrink treatment and competes
   with the fixed action column.

## Evidence

- `tools/print-lineage-ui/src/pages/ProjectDetail.tsx` renders each board as a
  horizontal flex row. Its content wrapper has no `min-width: 0` equivalent,
  and `board.board_label` is rendered without a word-break utility.
- `tools/print-lineage-ui/src/pages/ProjectDetail.test.tsx` already supplies
  planned-board summaries and is the focused regression-test surface.
- The existing build-plan requirement in
  `openspec/specs/make-project-lifecycle/spec.md` requires planned boards to
  appear in the project build plan. This defect concerns readable rendering of
  that existing content, not a new planning capability.

## What Changes

Constrain the board-details column and allow long labels to wrap without
changing their text or the existing board actions.

## Restoration Scope

- Constrain the board-details flex child so it may shrink within the card.
- Allow long board labels to wrap, including labels without convenient
  whitespace breakpoints.
- Preserve the current sequence, completion badge, metadata, ordering actions,
  Log print link, and Delete action.
- Add focused rendering coverage for a long label and the existing controls.

## Regression Acceptance

- A long unbroken board label remains inside the board card and exposes
  wrapping styles at constrained widths.
- The sequence and Done/Pending badge remain adjacent to the label content.
- Move, Log print, and Delete controls remain present and usable.
- Ordinary short labels retain the current visual hierarchy and behavior.

## Non-Goals

- Renaming or truncating PlannedBoard or GCodeFile labels.
- Adding tooltips, copy controls, or a redesigned board-card layout.
- Changing build-plan data, ordering, completion, or print-log behavior.

## Spec Impact

None. This change restores readable rendering of the existing Project Detail
build-plan behavior. If implementation requires changed requirements, promote
it to the `spec-driven` schema.

## Impact

- Affected code:
  `tools/print-lineage-ui/src/pages/ProjectDetail.tsx`
- Affected tests:
  `tools/print-lineage-ui/src/pages/ProjectDetail.test.tsx`
- No backend, API, persistence, dependency, or data-migration changes.
