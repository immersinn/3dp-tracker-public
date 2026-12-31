## Context

The previously documented canonical topology was inverted. The approved model
is:

```text
SlicedFile --EXPORTED_TO--> GCodeFile --PRINTED_AS--> Print
PlannedBoard --TARGETS--> GCodeFile
```

A `SlicedFile` is the `.3mf` master. Its exported `GCodeFile` is the
printer-ready artifact and remains the direct source of an actual `Print`.
Likewise, a `PlannedBoard` remains directly targeted at that GCodeFile.

This is a breaking, cross-layer correction to the API, model, database, graph,
frontend, and planning contracts—not a migration-only change. The offline
migration applies the same corrected contract to existing data conservatively.

Some existing planned boards have a BuildPart-to-SlicedFile master reference
but no explicit SlicedFile-to-GCodeFile source edge. The correction is an
additive, offline backfill for that missing provenance only.

## Goals / Non-Goals

**Goals**

- Add only proven master-to-GCode source relationships.
- Preserve every canonical direct-print and planned-board-target relationship.
- Make missing, ambiguous, and conflicting source evidence auditable without
  guessing.
- Keep the API, model, database, graph, frontend, and planning contracts
  aligned to the approved topology.
- Keep the established dry-run, lock, backup, transaction, rollback, and
  idempotency protections.

**Non-Goals**

- Retargeting a print or board.
- Reversing or deleting edges.
- Treating `BuildPart --REFERENCES--> SlicedFile` as a general lineage edge or
  a source of inference outside a paired planned-board output.
- Using names, paths, timestamps, directories, or other metadata to select a
  source.
- New API, model, database, graph, frontend, or planning behavior beyond the
  approved contract correction.

## Decisions

### 1. SlicedFile is the master and EXPORTED_TO is canonical

`SlicedFile --EXPORTED_TO--> GCodeFile` records that a slicer master explicitly
produced an output. `GCodeFile --PRINTED_AS--> Print` and
`PlannedBoard --TARGETS--> GCodeFile` are canonical and untouched by this
migration.

### 2. Planned-board creation distinguishes UI state from atomic persistence

The authoritative sequence is documented in
[`docs/workflows.md`](../../../docs/workflows.md#4-add-and-reorder-plannedboards-under-a-buildpart).
Project Detail first creates the Project and its BuildPart, then records a
`.3mf` SlicedFile master with `BuildPart --REFERENCES--> SlicedFile`. Board
submission is blocked with no master, auto-selects the only master, or requires
an explicit selection when multiple masters exist.

The API, model, database, graph, frontend, and planning contracts implement
this breaking correction together. The API validates the selected/reference
master and performs the board write in one SQLite transaction: insert
PlannedBoard, `REQUIRES_BOARD`, `TARGETS`, and, when no source exists,
`SlicedFile --EXPORTED_TO--> GCodeFile`. It reuses a matching source and
rejects a different existing source so each GCodeFile has at most one source.
The direct `GCodeFile --PRINTED_AS--> Print` relationship is not created or
retargeted by board creation or migration.

### 3. Planned-print execution identity depends on the result

A `SATISFIES_PLAN` link identifies the board the attempt concerns; its
`PRINTED_AS` GCodeFile records what actually executed. A successful planned
print MUST use the board's `TARGETS` GCodeFile and is locked to that target in
the planned-print edit flow. A failed or partial planned attempt does not
complete the board and MAY retain or change its actual execution GCodeFile,
including one different from the board target.

The same target check applies when a linked failed/partial attempt transitions
to `success`; the UI and API must prevent a success from retaining a
non-target execution GCodeFile. A new board-targeted entry starts with its
target prefilled and locked. This distinguishes a plan's required output from
the factual output used by an unsuccessful attempt.

#### Atomic execution-update operation

Editing an existing Print's execution GCodeFile and final `result` is one
server operation, not a client sequence of a metadata PATCH and
`PRINTED_AS` deletion/creation. The operation receives the final result and
execution GCodeFile together and opens one transaction. Before it mutates
either record, it reads the Print's `SATISFIES_PLAN` and its board's `TARGETS`
edge when applicable, then validates the proposed final state:

- a board-linked `success` MUST use the target GCodeFile;
- a board-linked `fail` or `partial` MAY use another actual GCodeFile; and
- a Print without a board link retains the normal actual-execution behavior.

For a valid request, the operation updates the Print metadata and changes its
sole `PRINTED_AS` edge, if needed, in the same transaction. For a validation
error or failed transaction, it commits neither mutation: the complete
pre-request metadata blob and `PRINTED_AS` edge remain unchanged. The UI sends
only this operation for the coupled edit and preserves its form state on an
error; it does not perform compensating edge writes.

**Delivery note:** the post-review backend/UI implementation and validation of
this atomic result-sensitive execution-update behavior are complete.

### 4. The candidate proof is structural and scoped to one BuildPart

For each canonical GCodeFile reached by a direct print or a board target, the
migration collects SlicedFile candidates only where all of the following are
true:

```text
BuildPart --REQUIRES_BOARD--> PlannedBoard --TARGETS--> GCodeFile
BuildPart --REFERENCES--> SlicedFile
```

The BuildPart on both paths must be the same. Candidates are distinct
SlicedFile ids, not edge instances. Exactly one candidate is safe; zero is
`unresolved` and more than one is `ambiguous`. These outcomes receive no
mutation. An exact existing source is `already_linked`. A different existing
source is a `conflict`: it remains intact, is auditable, causes the unresolved
exit status, and blocks insertion of the structurally proven candidate.

### 5. Apply is additive and idempotent

For a safe candidate, apply inserts `SlicedFile --EXPORTED_TO--> GCodeFile`
only if that GCodeFile has no source edge. Multiple boards sharing a GCodeFile
produce one candidate record and at most one inserted source edge. Existing
matching source edges are reported as `already_linked`, with no insert; a
different source is a no-mutation `conflict` finding.

### 6. Operational safety is unchanged

Dry run uses a read-only connection and creates no database artifact. Apply
acquires the existing `<resolved-db-path>.app.lock`, creates and validates a
timestamped SQLite-native sibling backup, then inserts every proven edge in one
`BEGIN IMMEDIATE` transaction. Any mutation failure rolls back the whole
transaction; lock contention occurs before backup or mutation.

## Risks / Trade-offs

- **Incomplete references leave provenance absent.** This is intentional:
  reporting an unresolved source is safer than inferring it.
- **A shared GCodeFile can be associated with multiple masters.** This is
  reported as ambiguous rather than assigning one source edge.
- **An existing different source may be historically intentional.** It is
  preserved and reported as a conflict; structural proof does not add a second
  source edge.

## Migration Plan

1. Stop all API processes using the database.
2. Run `lineage migrate-print-execution-model --db <path>` and review the
   JSON/table evidence.
3. Confirm safe candidates are derived solely from the paired structural paths
   above and that no candidate conflicts with a different existing source.
4. Run with `--yes`, retain the printed verified-backup path, and verify the
   before/after counts.
5. For HDRY, expect 231 nodes / 356 edges before and 231 nodes / 409 edges
   after: exactly 53 new source edges, 7 `REFERENCES`, 63 `REQUIRES_BOARD`, 63
   GCode targets, 59 direct prints, and 24 unresolved print-only GCodes.
6. Restore the verified backup if rollout validation fails; do not manually
   reverse or retarget edges.

## Open Questions

The topology and candidate rule are decided. The atomic result-sensitive
planned-print execution update, in-transaction master-reference recheck, and
complete Project Detail inventory pagination remain pending implementation
review and validation; do not treat this active change as complete until they
pass their focused checks.
