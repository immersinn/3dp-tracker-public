## ADDED Requirements

### Requirement: Planned Board Print Logging Uses the Standard Print Entity
The system SHALL allow a planned board entry from the lifecycle build-planning
layer to launch a board-targeted print logging flow. That flow SHALL create the
same `Print` entity already used by the existing Print Log and SHALL NOT
introduce a second print-record type. When board/project context is available,
the board-targeted flow SHALL prefill that context while preserving the current
generic Print Log path for ad-hoc logging.

#### Scenario: Board-targeted print log reuses Print
- **WHEN** a user starts print logging from a planned board entry
- **THEN** the system opens a contextual flow that still creates a standard
  `Print` record

#### Scenario: Generic print log still exists
- **WHEN** a user wants to log a print that is not tied to a planned board
- **THEN** the existing generic Print Log flow remains available

### Requirement: Planned Board Completion Comes From Successful Prints
The system SHALL link a standard `Print` record back to its planned board entry
via `SATISFIES_PLAN` when that print is logged from board context. A planned
board entry SHALL be marked complete on the first linked Print with
`result = success`. Linked
prints with `result = fail` or `result = partial` SHALL NOT complete the board.
If repeated copies of the same `GCodeFile` are required, each planned board
entry SHALL require its own successful Print.

#### Scenario: First successful print completes the board
- **WHEN** a planned board entry receives its first linked Print with
  `result = success`
- **THEN** that planned board entry becomes complete

#### Scenario: Partial print does not complete the board
- **WHEN** a linked Print has `result = partial`
- **THEN** the planned board entry remains pending

#### Scenario: Repeated copies require separate successes
- **WHEN** two planned board entries reference the same `GCodeFile`
- **THEN** each entry remains pending until it has its own linked successful
  Print

### Requirement: Planning Links Stay Out of Lineage Traversal
The `SATISFIES_PLAN` relationship and any related lifecycle-planning links
SHALL be treated as non-derivation relationships. Existing lineage traversal
and lineage graph views SHALL continue to focus on artifact provenance and
SHALL NOT include planning nodes or planning-only relationships unless a
planning-specific view requests them.

#### Scenario: Artifact lineage excludes planning nodes
- **WHEN** lineage is queried for a `Print`, `GCodeFile`, or `Project`
- **THEN** planning-specific nodes and planning-only relationships are not
  included in the normal lineage response
