## MODIFIED Requirements

### Requirement: Ordered Planned Board Entries
The system SHALL allow each `BuildPart` to own an ordered list of
`PlannedBoard` entries via `REQUIRES_BOARD` edges. Each edge SHALL carry a
positive integer `sequence` unique within that BuildPart. Each PlannedBoard
SHALL target exactly one printer-ready `GCodeFile` through a `TARGETS` edge.
Repeated copies SHALL be represented as distinct PlannedBoard entries even when
they target the same GCodeFile.

#### Scenario: Board targets printer-ready GCode
- **WHEN** a user adds a planned board to a BuildPart
- **THEN** the board targets one GCodeFile and appears in sequence order

#### Scenario: Planned board references a sliced plate
- **WHEN** a user assigns `lid-plate-a_001.gcode` to a printable part
- **THEN** the resulting `PlannedBoard` targets that `GCodeFile` as the
  required board artifact

#### Scenario: Explicit per-part ordering
- **WHEN** a BuildPart has three PlannedBoard entries
- **THEN** the system stores and displays an explicit order such as 1, 2, 3
  rather than inferring order from filename or creation time

#### Scenario: Repeated GCode remains distinct work
- **WHEN** two board entries target the same GCodeFile
- **THEN** each entry has its own sequence and requires its own successful
  Print to complete

#### Scenario: Repeated board uses separate entries
- **WHEN** the same `GCodeFile` must be printed twice
- **THEN** the build plan contains two separate `PlannedBoard` entries, each
  of which needs its own successful Print to be completed

### Requirement: Burndown From Planned Board Completion
The system SHALL compute burndown from `PlannedBoard` entries. A
`PlannedBoard` entry SHALL remain pending until the first linked Print record
with `result = success` and a `GCodeFile --PRINTED_AS--> Print` edge from that
board's `TARGETS` GCodeFile is recorded. `fail` and `partial` results SHALL
remain visible as actual attempts, MAY retain or change a non-target execution
GCodeFile, and SHALL NOT complete the board. `BuildPart` and lifecycle project
burndown SHALL roll up from the completion status of their `PlannedBoard`
entries.

When an existing linked Print's final result and execution GCodeFile are
edited, the system SHALL validate and persist that coupled state in one atomic
server operation. A rejected target-match validation SHALL leave the existing
Print metadata and `PRINTED_AS` edge unchanged, so burndown continues to
reflect the pre-edit attempt.

#### Scenario: Successful target print completes a board
- **WHEN** a planned board entry receives its first linked Print with
  `result = success` whose execution GCodeFile is the board target
- **THEN** that board entry becomes complete and the related part/project
  burndown counts update

#### Scenario: Successful print completes a board
- **WHEN** a planned board entry is linked to its first Print record whose
  `result` is `success`
- **THEN** that board entry becomes complete and the related part/project
  burndown counts update

#### Scenario: Failed or partial actual attempt does not complete a board
- **WHEN** a Print linked to a planned board entry has `result = fail` or
  `result = partial`, including when its execution GCodeFile differs from the
  board target
- **THEN** the board entry remains pending

#### Scenario: Failed print does not complete a board
- **WHEN** a Print linked to a planned board entry has `result = fail`
- **THEN** the board entry remains pending

#### Scenario: Success transition requires the target GCode
- **WHEN** a failed or partial Print linked to a PlannedBoard is changed to
  `result = success`
- **THEN** the change is accepted only when its execution GCodeFile is the
  board target

#### Scenario: Rejected success transition preserves pending attempt
- **GIVEN** a partial Print linked to a board records a non-target actual
  GCodeFile
- **WHEN** an edit requests `result = success` while retaining that GCodeFile
- **THEN** the edit is rejected atomically, its prior result and
  `PRINTED_AS` edge remain unchanged, and the board remains pending

#### Scenario: Part burndown rolls up from boards
- **WHEN** a printable part has four planned board entries and two of them are
  complete
- **THEN** the part burndown shows `2 / 4` complete
