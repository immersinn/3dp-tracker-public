## ADDED Requirements

### Requirement: Preview and Confirm Planned Board Import

The lifecycle build-plan surface SHALL allow a user to select exactly one
BuildPart and preview a bulk import from one server-visible directory. The
user SHALL choose one default producing SlicedFile master for the batch, and
each row MAY override it only with a SlicedFile master already referenced by
that BuildPart. Preview SHALL perform no graph writes.

Every discovered `.gcode` row SHALL be selected by default, shown in
deterministic preview order, and remain editable for selection, planned-board
label, notes, and producing master. The row's discovered canonical path,
identity, and scanner metadata SHALL be read-only. Users MAY uncheck rows but
MUST NOT add arbitrary rows.

#### Scenario: Preview uses one part and default master

- **WHEN** a user starts import from a BuildPart with two referenced SlicedFile
  masters and selects one permitted directory plus one default master
- **THEN** the preview is scoped to that BuildPart, displays all immediate
  `.gcode` rows selected by default, and assigns the chosen master to each row
  without writing nodes or edges

#### Scenario: Row override is limited to referenced masters

- **WHEN** a user changes one row to a SlicedFile master referenced by the same
  BuildPart
- **THEN** the row accepts the override and the other rows retain the batch
  default unless separately edited

#### Scenario: Unreferenced master is rejected

- **WHEN** a user or tampered request assigns a row a SlicedFile master not
  referenced by the selected BuildPart
- **THEN** the preview/commit flow reports a validation error and performs no
  writes

#### Scenario: Rows can be omitted but not invented

- **WHEN** a user unchecks two discovered rows and submits the remaining rows
- **THEN** only the checked preview rows are eligible for commit, and there is
  no control or accepted request shape for adding an arbitrary file row

### Requirement: Deterministic Lifecycle Sequence Append

The bulk import SHALL append selected PlannedBoards after the current maximum
sequence of the target BuildPart. Selected rows SHALL receive consecutive
positive sequences according to preview order, and unchecked rows SHALL not
consume sequence numbers. Existing board sequences SHALL remain unchanged.

#### Scenario: Selected rows append in preview order

- **GIVEN** a BuildPart whose highest existing sequence is 4
- **WHEN** the preview order is `a.gcode`, `b.gcode`, `c.gcode` and `b.gcode` is
  unchecked
- **THEN** the committed boards receive sequences 5 and 6 for `a.gcode` and
  `c.gcode`, respectively

#### Scenario: Existing order is preserved

- **WHEN** a bulk import is committed for a BuildPart that already has boards
- **THEN** existing board sequences and their target relationships remain
  unchanged and new boards start after the previous maximum

### Requirement: Bulk Import Preserves Planned Board Invariants

Each committed row SHALL produce one distinct PlannedBoard owned by the
selected BuildPart through `REQUIRES_BOARD` and targeting exactly one
GCodeFile through `TARGETS`. Repeated copies remain distinct PlannedBoards.
The producing SlicedFile master SHALL be represented through the canonical
`EXPORTED_TO` provenance relationship, and the operation SHALL preserve the
existing lifecycle burndown and standard Print completion semantics.

#### Scenario: One row creates one planned board

- **WHEN** one row is selected and committed with a valid GCode output
- **THEN** one PlannedBoard is created with one `REQUIRES_BOARD` edge, one
  `TARGETS` edge, and the selected master's canonical provenance link

#### Scenario: Repeated exact output remains separate work

- **WHEN** two discovered rows are valid selections for the same canonical
  GCode output path
- **THEN** they result in distinct PlannedBoard entries with distinct
  sequences, while reusing the one GCodeFile

#### Scenario: Burndown remains print-driven

- **WHEN** imported PlannedBoards have not yet received successful standard
  Print records
- **THEN** they remain pending and lifecycle burndown follows the existing
  PlannedBoard completion rules

### Requirement: Bulk Import Preview and Commit Errors

The lifecycle UI SHALL show explicit errors for invalid roots, traversal or
out-of-root paths, missing or invalid BuildParts/masters, stale or tampered
previews, exact-path provenance conflicts, idempotency conflicts, and
transaction failures. It SHALL preserve the user's row edits for correction
when commit is rejected and SHALL refresh the build plan only after a
successful complete commit.

#### Scenario: Invalid directory leaves no preview

- **WHEN** the user submits a missing, non-directory, or out-of-root source
  directory
- **THEN** the UI shows an actionable error, displays no commit-ready rows, and
  the graph is unchanged

#### Scenario: Commit failure preserves edits

- **WHEN** commit rejects one row because its source master or provenance is
  invalid
- **THEN** the UI keeps the preview rows and the user's selection, labels,
  notes, and master overrides available for correction, with no partial boards

#### Scenario: Successful commit refreshes the plan

- **WHEN** the atomic commit succeeds
- **THEN** the UI displays the stable created/reused result and reloads the
  selected BuildPart's plan and board sequences
