## ADDED Requirements

### Requirement: Constrained Bulk GCode Discovery

The backend SHALL provide a bulk-import discovery mode that accepts a selected
server-visible directory, scans only its immediate regular-file children with
the `.gcode` extension, and returns suggestions in deterministic canonical-path
order. The discovery mode SHALL validate the source directory and every
returned path against configured scan roots, resolving symlinks before
containment checks. It SHALL reject traversal, symlink escapes, and
out-of-root paths. This requirement SHALL be exposed separately from the
generic `/scan` contract unless that contract is explicitly reconciled by a
delivered change.

#### Scenario: Immediate GCode files are previewed

- **WHEN** a permitted directory contains `a.gcode`, `b.gcode`, a nested
  `subdir/c.gcode`, and `notes.txt`
- **THEN** bulk discovery returns only `a.gcode` and `b.gcode`, ordered by
  canonical path, with scanner metadata and no graph writes

#### Scenario: Traversal and root escape are rejected

- **WHEN** a bulk discovery request names a directory containing `..` or a
  symlink whose resolved target is outside every configured scan root
- **THEN** the backend rejects the request and returns no suggestions or graph
  mutations

#### Scenario: Generic scanner compatibility is preserved

- **WHEN** the generic `/scan` endpoint is used by the existing scanner UI
- **THEN** its behavior is not silently changed by the bulk-import capability

### Requirement: Atomic Planned Board Bulk Commit

The backend SHALL expose a typed bulk-import commit operation scoped to one
BuildPart. The operation SHALL validate the preview identity, selected rows,
editable fields, referenced SlicedFile masters, canonical paths, and current
graph state before writing. In one transaction it SHALL create or reuse
GCodeFiles, create selected PlannedBoards, append unique positive
`REQUIRES_BOARD` sequences in preview order, create `TARGETS` edges, and create
or reuse the matching `SlicedFile --EXPORTED_TO--> GCodeFile` provenance edge.
Any validation, conflict, constraint, or persistence failure SHALL roll back
all writes, including idempotency state, and SHALL not leave a partial batch.

#### Scenario: Valid batch creates canonical graph records

- **WHEN** a preview for one BuildPart contains three selected `.gcode` rows
  with valid referenced masters and no conflicts
- **THEN** one commit creates or reuses the three GCodeFiles, creates three
  PlannedBoards, writes their `REQUIRES_BOARD` and `TARGETS` edges, and
  creates or reuses consistent `EXPORTED_TO` edges atomically

#### Scenario: Existing exact path is reused

- **WHEN** a selected row has a canonical path exactly equal to an existing
  GCodeFile path
- **THEN** the commit reuses that GCodeFile and does not create a duplicate

#### Scenario: Same label at another path remains distinct

- **WHEN** a selected row has the same label as an existing GCodeFile but a
  different canonical path
- **THEN** label matching does not reuse the existing node and the imported
  path remains a distinct GCodeFile identity

#### Scenario: Any failure rolls back the batch

- **WHEN** one row has an invalid master, conflicting provenance, stale path,
  or sequence conflict during commit
- **THEN** the backend rejects the request and none of the batch's nodes,
  edges, or idempotency writes are persisted

### Requirement: Idempotent Bulk Import Commit

The bulk-import commit request SHALL carry an idempotency key and a canonical
request fingerprint. A retry with the same key, target BuildPart, and identical
request SHALL return the prior successful result, including stable identifiers
and sequence assignments, without duplicating boards. Reuse of a key with a
different request SHALL be rejected without mutation. Idempotency records
SHALL be durable across backend process restarts.

#### Scenario: Retrying a successful commit is safe

- **WHEN** a client retries a successfully committed batch with the same
  idempotency key and identical request
- **THEN** the backend returns the prior result and creates no additional
  PlannedBoards, GCodeFiles, or edges

#### Scenario: Key reuse with changed payload is rejected

- **WHEN** a client reuses an idempotency key with a different selected row,
  label, master, or target BuildPart
- **THEN** the backend returns an idempotency conflict and performs no writes

### Requirement: Canonical Path and Provenance Safety

Bulk import SHALL identify GCodeFiles only by exact canonical path and
`GCodeFile` type. It SHALL never use labels, filenames, timestamps, directory
names, or other heuristics for reuse. If the selected SlicedFile master
differs from an existing `EXPORTED_TO` source for a reused GCodeFile, the
operation SHALL reject the complete batch and preserve the existing graph.

#### Scenario: Conflicting source is preserved

- **WHEN** a reused exact-path GCodeFile already has an `EXPORTED_TO` edge from
  a different SlicedFile than the row's selected master
- **THEN** the batch is rejected, the existing source edge remains unchanged,
  and no other row is committed

#### Scenario: Matching source is reused

- **WHEN** a reused exact-path GCodeFile already has an `EXPORTED_TO` edge from
  the row's selected master
- **THEN** the commit reuses that edge and does not create a duplicate source
  edge
