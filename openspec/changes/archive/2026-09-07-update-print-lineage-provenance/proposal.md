# Change: Correct Print-Lineage Provenance Contracts and Backfill

## Why

The prior change artifacts incorrectly reversed the print-lineage topology and
described a migration that would retarget canonical print and board edges.
They also incorrectly narrowed this approved, delivered correction to a
migration-only scope. The approved model instead treats a `.3mf` `SlicedFile`
as the master that exports a `GCodeFile`, which is directly printed and
directly targeted by a planned board.

## What Changes

### 1. Correct the approved execution and planning contracts

- Canonical provenance is `SlicedFile --EXPORTED_TO--> GCodeFile
  --PRINTED_AS--> Print`.
- `PlannedBoard --TARGETS--> GCodeFile` remains canonical.
- Planned-print execution identity is result-sensitive: a successful planned
  print must use its board target, while failed or partial planned attempts
  retain or may correct the actual GCodeFile that ran.
- Editing an existing Print's execution GCodeFile and final result requires one
  atomic server operation. It validates the final pair before mutation; a
  rejected validation leaves the existing Print metadata and `PRINTED_AS`
  relationship unchanged.
- `BuildPart --REFERENCES--> SlicedFile` remains a master reference. It is
  authoritative only as evidence for this planned-board GCode backfill.
- **BREAKING:** Correct the API, model, database, graph, frontend, and
  planning contracts to this topology, including atomic planned-board creation
  with explicit or unambiguous master selection and one source per GCodeFile.

### 2. Replace the unsafe retargeting migration

- The offline migration adds missing `SlicedFile --EXPORTED_TO--> GCodeFile`
  relationships only.
- A GCodeFile is eligible only when exactly one SlicedFile is proven through
  the same BuildPart's `REQUIRES_BOARD → TARGETS` path and `REFERENCES` edge.
- The migration deduplicates shared GCodes and source edges, preserves
  missing/multiple candidates and a differently sourced GCodeFile as audit
  records, and never infers a candidate from labels, paths, timestamps, or
  directories.
- It retains the established read-only dry run, shared app lock, verified
  backup, transaction, and rollback behavior.

### 3. Correct operator and specification material

- Correct the migration command help, data-model and workflow arrows, operator
  procedure, decision record, proposal/design/spec/task/effort artifacts, and
  predecessor topology references in the graph-UX proposal.
- Record the approved HDRY rehearsal: 231 nodes / 356 edges before, exactly 53
  added source edges, and 231 nodes / 409 edges after. Canonical direct-print
  and board-target edges remain unchanged.

## Impact

- Affected specs: `print-lineage`, `make-project-lifecycle`
- Affected code: breaking API/model/database/graph/frontend/planning contract
  corrections, plus the offline migration command and focused migration tests
- Affected docs: data model, workflows, package README, and active change
  artifacts
- Persisted data: apply is additive, conservative, and idempotent

## Non-Goals

- No API, model, database, graph, frontend, or planning changes beyond the
  approved breaking contract corrections above.
- No rewiring, reversal, deletion, or reinterpretation of canonical
  `GCodeFile --PRINTED_AS--> Print` or
  `PlannedBoard --TARGETS--> GCodeFile` edges.
- No candidate inference from names, paths, timestamps, directories, or
  unpaired BuildPart references.

## Delivery state

The cross-layer provenance correction and post-review hardening are delivered
and validated: the backend/API/model/database/graph, frontend/planning,
conservative migration, focused tests, and operator/OpenSpec documentation all
implement the approved contract. The active change remains pending review and
merge only; live migration remains a separate explicit operator action.
