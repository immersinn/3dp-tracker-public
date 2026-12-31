# Change: Add Make-Project Lifecycle Build Planning

## Why

The shipped print-lineage tracker can record completed prints and the artifact
chain behind them, but it cannot answer a basic build-phase question:

> For this project, what are all the boards I still need to print, grouped by
> part, and what has already been completed?

Today there is no first-class way to:

- define printable parts/components within a project,
- attach the ordered set of required boards (individual `.gcode` plates
  sliced from a `.3mf` master) to each part,
- log a print against one of those planned boards using the existing Print
  entity, and
- compute burndown from real print outcomes rather than manual checkboxes.

This change turns the deferred lifecycle stub into a concrete **build-phase
planning** slice inside the existing `print-lineage` app. In v1, the build plan
is anchored on the existing `Project` detail experience rather than a separate
`MakeProject` UI.

## What Changes

### Make-project lifecycle

- Add a build-phase model for **`BuildPart`** entries under an existing
  print-lineage `Project`.
- Add ordered **`PlannedBoard`** entries under each `BuildPart`.
- Define each `PlannedBoard` as **one required successful print** of a
  specific `GCodeFile` (`.gcode`) plate — the actual execution-ready board
  sliced from a `.3mf` master.
- Allow a `BuildPart` to **reference** one or more `SlicedFile` (`.3mf`)
  master files for informational/planning context. These references are not
  individually completable and do not affect burndown.
- Allow repeated copies of the same `.gcode` board by creating **multiple
  planned board entries**, each with its own explicit order.
- Add burndown behavior at the **board**, **part**, and **project** levels.
- Bridge planning to execution with `REALIZED_BY`, `REQUIRES_BOARD`,
  `REFERENCES`, `TARGETS`, and `SATISFIES_PLAN` relationships.

### Print-lineage integration

- Keep the existing generic `Print` log flow.
- Add a **board-targeted entry path** that pre-fills board/project context but
  still creates the same `Print` entity already used elsewhere.
- Link planned boards to the resulting print records and mark a board complete
  on the **first linked successful print**.
- Treat new planning relationships as **non-derivation** so they do not change
  current lineage traversal behavior.

### Scope boundaries

- This proposal is intentionally limited to the **build phase**.
- Research notes, design decisions, BOM/non-printed parts, assembly steps, and
  automatic plan generation from directory layout are all deferred.
- A distinct `MakeProject` UI or separate lifecycle module remains deferred;
  the first slice ships on the current `Project` detail page.

## Impact

- **Affected specs**
  - `make-project-lifecycle` (new capability being fleshed out from stub)
  - `print-lineage` (integration with standard Print logging and lineage rules)
- **Affected code**
  - `tools/print-lineage/src/lineage/models.py`
  - `tools/print-lineage/src/lineage/db.py`
  - `tools/print-lineage/src/lineage/graph.py`
  - `tools/print-lineage/src/lineage/api.py`
  - `tools/print-lineage-ui/src/pages/Projects.tsx`
  - `tools/print-lineage-ui/src/pages/ProjectDetail.tsx`
  - `tools/print-lineage-ui/src/pages/PrintLog.tsx`
  - new or updated UI for printable parts / planned boards / burndown
- **Design needed**
  - Yes — this change crosses lifecycle planning, artifact lineage, and print
    logging, and it introduces new planning relationships that must stay out of
    derivation traversal. `design.md` captures the proposed data model, UI
    shape, and Mermaid flow diagrams.

## Non-Goals

- Modeling purchased/non-printed BOM items
- Assembly instructions or task tracking
- Replacing the existing free-form print log flow
- Using filename order as the canonical board order
- Counting a failed or partial print as board completion

## Implementation Gate

Any implementation that follows this proposal MUST use the repository worktree
workflow (`feature/*`, `wip/*`, `claude/*`, or `copilot/*` branch), be pushed,
and open a PR to `dev` before the work is considered complete.
