# Decision Points

## Approved canonical topology and additive migration

**Status:** Decided — user-approved; supersedes every earlier inverse-topology
decision in this change.

### Decision

`SlicedFile` is the `.3mf` slicer master. The canonical execution path is:

```text
SlicedFile --EXPORTED_TO--> GCodeFile --PRINTED_AS--> Print
PlannedBoard --TARGETS--> GCodeFile
```

`GCodeFile --PRINTED_AS--> Print` and
`PlannedBoard --TARGETS--> GCodeFile` are existing canonical records. The
migration SHALL add an explicit `SlicedFile --EXPORTED_TO--> GCodeFile`
relationship when, and only when, exactly one SlicedFile is structurally
proven by:

```text
BuildPart --REQUIRES_BOARD--> PlannedBoard --TARGETS--> GCodeFile
BuildPart --REFERENCES--> SlicedFile
```

Both paths MUST use the same BuildPart. BuildPart references are authoritative
only for this planned-board GCode-output migration. The migration SHALL
deduplicate shared GCodes and matching source edges, shall not use names,
paths, timestamps, directories, or other heuristic context, and shall retain
missing/multiple candidates unchanged as audit findings. A matching existing
source is `already_linked`. A different existing `EXPORTED_TO` source is a
`conflict` finding: the migration SHALL preserve every record, insert no
second source edge, and return its nonzero unresolved status.

It SHALL never retarget prints or boards, reverse edge direction, or delete
canonical edges. The prior decision that treated `GCodeFile --SLICED_TO-->
SlicedFile --PRINTED_AS--> Print` as canonical, or that removed/replaced
direct-print and board-target edges, is superseded and invalid.

This approved correction is breaking and cross-layer: it covers the API,
model, database, graph, frontend, and planning contracts as well as the
offline migration. It is not a migration-only change.

## Atomic existing-Print execution update

**Status:** Decided — implemented and validated.

### Decision

An edit to an existing Print's execution GCodeFile and final `result` SHALL
be one atomic server operation. It SHALL validate the proposed final pair
before it changes the Print metadata or its `GCodeFile --PRINTED_AS--> Print`
edge. For a Print linked to a PlannedBoard, `result = success` requires the
board's `TARGETS` GCodeFile; `fail` and `partial` may use a different actual
GCodeFile.

On validation failure or transaction failure, the operation SHALL preserve the
pre-request Print metadata and `PRINTED_AS` edge exactly. The client SHALL
not implement the update as independent metadata PATCH and edge-rewrite calls
or attempt a compensating rewrite after a validation error.
