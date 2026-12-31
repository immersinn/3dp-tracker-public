## ADDED Requirements

### Requirement: Build-Phase Lifecycle Project Bridge
The system SHALL provide a build-phase planning model anchored on an existing
print-lineage `Project` in v1. That project SHALL be able to host the printable
parts and planned board queue needed to track build progress without requiring
the earlier research/design portion of a broader lifecycle system to exist
first.

#### Scenario: Existing project hosts the build plan
- **WHEN** a user opens the `Project` detail page for "Hydro Tower v1"
- **THEN** that project can host the build-plan surface for printable parts and
  planned boards

#### Scenario: Build-phase scope does not require research features
- **WHEN** a user creates or opens a project only to plan printable work
- **THEN** they can define the build plan without creating research notes,
  design decisions, or other earlier-phase records

### Requirement: Printable Parts Within a Lifecycle Project
The system SHALL allow a build-phase project to define one or more `BuildPart`
entries. Each `BuildPart` SHALL belong to exactly one `Project` in v1 and SHALL
act as the container for the ordered `PlannedBoard` work required to complete
that printable part. This first slice SHALL cover only
printable parts and SHALL NOT model purchased or non-printed BOM items.

#### Scenario: Single-part project
- **WHEN** a user creates a lifecycle project with one printable part named
  "Body"
- **THEN** the build plan shows one printable part with its own board queue and
  burndown

#### Scenario: Multi-part project
- **WHEN** a user creates printable parts named "Base", "Lid", and "Reservoir"
- **THEN** each part is tracked separately within the same lifecycle project

### Requirement: Ordered Planned Board Entries
Each `BuildPart` SHALL support one or more `PlannedBoard` entries. A
`PlannedBoard` entry SHALL:

- reference a specific `GCodeFile` (`.gcode`) artifact — the execution-ready
  plate sliced from a `.3mf` master, not the master itself,
- represent exactly one required successful print,
- have an explicit sequence order within its part, and
- be modeled as a separate entry for each repeated copy required, even when two
  entries reference the same `GCodeFile`.

#### Scenario: Planned board references a sliced plate
- **WHEN** a user assigns `lid-plate-a_001.gcode` to a printable part
- **THEN** the resulting `PlannedBoard` points to that `GCodeFile` as the
  required board artifact

#### Scenario: Explicit per-part ordering
- **WHEN** a printable part has three planned board entries
- **THEN** the system stores and displays an explicit order such as 1, 2, 3
  rather than inferring order from filename or creation time

#### Scenario: Repeated board uses separate entries
- **WHEN** the same `GCodeFile` must be printed twice
- **THEN** the build plan contains two separate `PlannedBoard` entries, each
  of which needs its own successful print to be completed

### Requirement: Printable Parts Reference Master Slicer Files
A `BuildPart` SHALL be able to reference zero or more `SlicedFile` (`.3mf`)
master files for informational/planning context, independent of its
`PlannedBoard` queue. This reference SHALL NOT itself be completable and
SHALL NOT be counted in board, part, or project burndown. A `BuildPart` MAY
reference a `SlicedFile` master before any `GCodeFile` boards have been
sliced from it.

#### Scenario: Part references a single 3mf master
- **WHEN** a user attaches `rollers.3mf` to the "Rollers" printable part
- **THEN** the part records a reference to that `SlicedFile` master, visible
  alongside its planned boards, and burndown counts are unaffected

#### Scenario: Part references multiple 3mf masters
- **WHEN** a user attaches both `spool_warehouse_v4.3mf` and
  `spool_warehouse_v4_os.3mf` to the "Spool Warehouse Upgrade" printable part
- **THEN** the part records references to both `SlicedFile` masters
  simultaneously

#### Scenario: 3mf master with no sliced boards yet
- **WHEN** a user attaches a `SlicedFile` master to a printable part that has
  zero `PlannedBoard` entries
- **THEN** the reference is recorded and displayed, and the part's burndown
  remains `0 / 0` rather than blocked or errored

### Requirement: Burndown From Planned Board Completion
The system SHALL compute burndown from `PlannedBoard` entries. A `PlannedBoard`
entry SHALL remain pending until the first linked Print record with
`result = success` is recorded for that board entry. `fail` and `partial`
results SHALL remain visible in history but SHALL NOT complete the board.
`BuildPart` and lifecycle project burndown SHALL roll up from the completion
status of their `PlannedBoard` entries.

#### Scenario: Successful print completes a board
- **WHEN** a planned board entry is linked to its first Print record whose
  `result` is `success`
- **THEN** that board entry becomes complete and the related part/project
  burndown counts update

#### Scenario: Failed print does not complete a board
- **WHEN** a Print linked to a planned board entry has `result = fail`
- **THEN** the board entry remains pending

#### Scenario: Part burndown rolls up from boards
- **WHEN** a printable part has four planned board entries and two of them are
  complete
- **THEN** the part burndown shows `2 / 4` complete
