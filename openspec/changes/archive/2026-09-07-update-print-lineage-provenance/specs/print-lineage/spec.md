## ADDED Requirements

### Requirement: Planned-Board GCode Provenance Backfill
The CLI SHALL provide `migrate-print-execution-model` to inventory and
optionally add missing canonical `SlicedFile --EXPORTED_TO--> GCodeFile`
provenance. A GCodeFile SHALL be eligible only when exactly one SlicedFile is
proven through both `BuildPart --REQUIRES_BOARD--> PlannedBoard --TARGETS-->
GCodeFile` and that same BuildPart's `--REFERENCES--> SlicedFile` edge.
Candidates SHALL be deduplicated by SlicedFile id, and a shared GCodeFile SHALL
receive at most one source edge. A matching existing source edge SHALL be
reported as `already_linked`. When a structurally proven candidate conflicts
with an existing source edge from a different SlicedFile, the migration SHALL
classify the record as `conflict`, preserve all records unchanged, and return
the unresolved nonzero status.

The default command SHALL be a no-write table or JSON inventory. `--yes` SHALL
acquire the application advisory lock, create and verify a SQLite-native
sibling backup, and insert all proven source edges in one transaction. It
SHALL not use labels, paths, timestamps, directories, or other heuristic
context to select a candidate. A missing or ambiguous candidate, or a
conflicting existing source, SHALL remain unchanged and auditable. Reapplying
the migration SHALL not add a duplicate matching source edge.

#### Scenario: Unique planned-board candidate adds source provenance
- **WHEN** a BuildPart references exactly one SlicedFile and owns a
  PlannedBoard that targets a GCodeFile
- **THEN** applying the migration adds
  `SlicedFile --EXPORTED_TO--> GCodeFile` and retains the existing board
  target and direct-print edges

#### Scenario: Shared GCode is deduplicated
- **WHEN** multiple PlannedBoards owned by the same BuildPart target the same
  GCodeFile and that part references one SlicedFile
- **THEN** applying the migration adds one matching source edge

#### Scenario: Missing or ambiguous master remains auditable
- **WHEN** a GCodeFile has no candidate or candidates from more than one
  SlicedFile
- **THEN** the migration reports the finding and makes no graph mutation for
  that GCodeFile

#### Scenario: Reapplying is idempotent
- **WHEN** the matching `SlicedFile --EXPORTED_TO--> GCodeFile` edge already
  exists
- **THEN** applying the migration does not add another matching source edge

#### Scenario: Existing different source remains a conflict
- **WHEN** one SlicedFile is structurally proven for a GCodeFile but a
  different SlicedFile already has an `EXPORTED_TO` edge to that GCodeFile
- **THEN** the migration reports `conflict`, makes no graph mutation for that
  GCodeFile, and returns the unresolved nonzero status

#### Scenario: HDRY rehearsal preserves canonical records
- **WHEN** the HDRY baseline has 231 nodes, 356 edges, 7 `REFERENCES`, 63
  `REQUIRES_BOARD`, 63 PlannedBoard-to-GCode `TARGETS`, 59 GCode-to-Print
  `PRINTED_AS`, and 24 print-only GCodeFiles without candidates
- **THEN** apply adds exactly 53 source edges, ends with 231 nodes and 409
  edges, retains every listed canonical edge count, and leaves the 24
  print-only findings unchanged

## MODIFIED Requirements

### Requirement: Graph Data Model
The system SHALL represent print artifacts as a directed graph where nodes are
typed artifacts (Project, BuildPart, PlannedBoard, SourceLink, CADFile,
SlicedFile, PrinterProject, GCodeFile, DocFile, Print, FilamentSpool) and
edges are typed derivation/membership/organizational relationships (INCLUDES,
REALIZED_BY, REQUIRES_BOARD, TARGETS, REFERENCES, SPAWNED, DERIVED_FROM,
SLICED_TO, PART_OF, EXPORTED_TO, DOCUMENTED_BY, PRINTED_AS, SATISFIES_PLAN,
USED_SPOOL). Each node type SHALL carry a type-specific metadata schema stored
as a JSON blob alongside common fields (id, label, tags, path, timestamps). A
SlicedFile MAY have multiple `SLICED_TO` edges from different CADFile nodes
(mixed-source plates).

For print execution, SlicedFile is the slicer master:
`SlicedFile --EXPORTED_TO--> GCodeFile --PRINTED_AS--> Print`.
`PlannedBoard --TARGETS--> GCodeFile` identifies the exact printer-ready
output required by a plan. Existing direct-print and board-target edges are
canonical and SHALL not be retargeted, reversed, or deleted by provenance
backfill. `BuildPart --REFERENCES--> SlicedFile` does not affect burndown and
is authoritative only as structural evidence for the planned-board GCode
provenance backfill. Each GCodeFile SHALL have at most one SlicedFile
`EXPORTED_TO` source. For a Print linked to a PlannedBoard by
`SATISFIES_PLAN`, a `success` result SHALL have exactly one
`GCodeFile --PRINTED_AS--> Print` edge from that board's `TARGETS` GCodeFile.
A `fail` or `partial` result SHALL remain an actual-attempt record and MAY
retain or change a different execution GCodeFile without completing the
board. A transition of such a linked Print to `success` SHALL enforce the
same target match.

Editing an existing Print's execution GCodeFile and final `result` SHALL use
one atomic server operation that accepts the proposed final pair. The server
SHALL validate that pair before modifying the Print metadata or its
`PRINTED_AS` edge. For a valid update, the final metadata and the replacement
execution edge, if it changed, SHALL commit in the same transaction. When the
validation rejects the pair or the transaction fails, the operation SHALL
leave the Print's pre-request metadata and `PRINTED_AS` edge unchanged. The
client SHALL use this operation rather than independently patching metadata
and rewriting the execution edge.

#### Scenario: Node with full metadata
- **WHEN** a GCodeFile node is created with path, printer, estimated_time_s,
  filament_g, nozzle_temp_c, bed_temp_c
- **THEN** all fields are persisted and retrievable by node id

#### Scenario: CAD derivation remains available
- **WHEN** a SLICED_TO edge is created from a CADFile node to a SlicedFile node
- **THEN** querying the CADFile's descendants returns the SlicedFile

#### Scenario: Edge records derivation
- **WHEN** a SLICED_TO edge is created from a CADFile node to a SlicedFile node
- **THEN** querying the CADFile's descendants returns the SlicedFile

#### Scenario: Canonical execution topology
- **WHEN** a SlicedFile master exports GCode and that output is printed
- **THEN** graph traversal follows
  `SlicedFile --EXPORTED_TO--> GCodeFile --PRINTED_AS--> Print`

#### Scenario: Canonical board target is retained
- **WHEN** a PlannedBoard targets a GCodeFile that has a proven SlicedFile
  master
- **THEN** the board continues to target that GCodeFile after provenance
  backfill

#### Scenario: Failed attempt retains its actual execution GCode
- **WHEN** a failed or partial Print linked to a PlannedBoard has an actual
  GCodeFile different from that board's target
- **THEN** the actual execution relationship remains editable and the board
  remains pending

#### Scenario: Successful planned print must match its board target
- **WHEN** a Print linked to a PlannedBoard is created or changed to
  `result = success`
- **THEN** its execution GCodeFile is the board's `TARGETS` GCodeFile or the
  write is rejected

#### Scenario: Atomic successful execution update
- **WHEN** a board-linked failed Print is changed to `result = success` with
  that board's target GCodeFile
- **THEN** the server commits the final Print metadata and `PRINTED_AS`
  relationship together in one operation

#### Scenario: Rejected execution update preserves existing state
- **GIVEN** a board-linked partial Print has metadata and a `PRINTED_AS` edge
  from a non-target actual GCodeFile
- **WHEN** an execution update requests `result = success` with that
  non-target GCodeFile
- **THEN** validation rejects the operation and the Print's metadata and
  `PRINTED_AS` edge remain exactly as they were before the request

### Requirement: Planned Board Print Logging Uses the Standard Print Entity
The system SHALL allow a planned board entry from the lifecycle build-planning
layer to launch a board-targeted print logging flow. That flow SHALL create the
same `Print` entity already used by the existing Print Log and SHALL NOT
introduce a second print-record type. When board/project context is available,
the board-targeted flow SHALL prefill that context while preserving the current
generic Print Log path for ad-hoc logging. A new board-targeted entry SHALL
prefill and lock its execution GCodeFile to the board target. When editing an
existing planned Print, that lock SHALL be result-sensitive: a successful
planned Print SHALL remain on the board target, while a failed or partial
planned Print MAY retain or change the actual GCodeFile that executed. A
transition to `success` SHALL enforce the board-target match. The UI SHALL
submit the final result and execution GCodeFile for an existing planned Print
in the one atomic server operation required by Graph Data Model, and SHALL
retain the edit form for correction when that operation rejects validation.

#### Scenario: Board-targeted print log reuses Print
- **WHEN** a user starts print logging from a planned board entry
- **THEN** the system opens a contextual flow that still creates a standard
  `Print` record

#### Scenario: Generic print log still exists
- **WHEN** a user wants to log a print that is not tied to a planned board
- **THEN** the existing generic Print Log flow remains available

#### Scenario: Failed planned attempt may record its actual GCode
- **WHEN** a user edits a planned Print with `result = fail` or
  `result = partial`
- **THEN** the GCodeFile selector remains available to retain or record the
  actual execution GCodeFile

#### Scenario: Successful planned print is locked to the board target
- **WHEN** a user creates or edits a planned Print with `result = success`
- **THEN** the execution GCodeFile is locked to and validated against that
  PlannedBoard's target

#### Scenario: Invalid planned-print edit leaves persisted provenance intact
- **GIVEN** a user is editing a failed planned Print that records a
  non-target actual GCodeFile
- **WHEN** the user selects `success` without changing to the board target
- **THEN** the UI receives the atomic operation's validation error, keeps the
  edit form available, and does not leave a changed result or `PRINTED_AS`
  relationship in persisted data
