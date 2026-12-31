# Implementation Progress and Pause State

**Recorded:** 2026-09-07
**Status:** Complete and independently reviewed. PR #27 is open against
`dev`; do not apply the live migration without a separate explicit operator
instruction.

## Approved model and behavior

- A master `.3mf` is a `SlicedFile`.
- Canonical provenance is:

  ```text
  SlicedFile --EXPORTED_TO--> GCodeFile --PRINTED_AS--> Print
  PlannedBoard --TARGETS--> GCodeFile
  ```

- Creating a component planned board must write its PlannedBoard,
  `REQUIRES_BOARD`, `TARGETS`, and necessary `EXPORTED_TO` edge atomically.
- With one component master reference, select it automatically. With several,
  require an explicit selection. With none, block board creation.
- Planned-print execution is result-sensitive: a `success` linked to a board
  must use the board's target GCodeFile; a `fail` or `partial` linked attempt
  can retain or change the actual GCodeFile it executed and remains pending.
- An existing Print edit sends its final result and execution GCodeFile to one
  atomic server operation. The server validates a board-linked success against
  `TARGETS` before mutation; a rejected validation preserves the complete
  prior Print metadata and `PRINTED_AS` edge.
- The live HDRY backfill is authorized only for 53 structurally unique
  master-to-GCode candidates. The 24 print-only GCodes without a candidate
  remain untouched.
- The standalone operator handoff is
  [`migration-handoff.md`](./migration-handoff.md). It is the authoritative
  production procedure; the concise companion workflow remains in
  `docs/workflows.md`.

## Delivered and validated

- The backend/API/model/database/graph, frontend/planning flow, conservative
  migration, focused tests, documentation, and OpenSpec artifacts were
  revised from the prior inverse topology to the approved model.
- `docs/workflows.md` now contains the requested Mermaid sequence diagram for:
  Project creation, BuildPart creation, `.3mf` master association, and board
  creation. It distinguishes Project Detail UI behavior from API/SQLite writes
  and covers one, multiple, and no-master cases.
- The migration was revised to add direct source edges only. It does not
  retarget boards or prints.
- The concise workflow now links its expected HDRY exit-`2` outcome to the
  authoritative post-apply validation procedure, so residual protected
  findings are not mistaken for a rollback condition.
- Read-only HDRY inventory recorded:

  | Metric | Value |
  |---|---:|
  | Nodes | 231 |
  | Edges before migration | 356 |
  | Safe source links to add | 53 |
  | Expected edges after backfill | 409 |
  | GCode-to-Print edges retained | 59 |
  | PlannedBoard-to-GCode edges retained | 63 |
  | Print-only, no-candidate GCodes protected | 24 |

- Validation completed before the post-review findings:

  | Surface | Result |
  |---|---|
  | Backend Ruff format/lint and pytest | 211 passed |
  | Frontend type-check, ESLint, Vitest, production build | passed; 130 passed, 8 skipped |
  | Strict OpenSpec validation | `update-print-lineage-provenance` and `update-lineage-graph-ux` valid |

## Post-review hardening completed

- `PATCH /prints/{id}/execution` atomically validates and persists a Print's
  final metadata/result and execution GCodeFile. A failed update retains the
  original metadata and `PRINTED_AS` edge.
- Successful planned Prints lock to their board target. Failed and partial
  attempts can explicitly record another actual GCodeFile. Legacy
  no-execution Prints retain metadata-only edits, while successful planned
  records can repair a missing execution edge from their locked board target.
- Planned-board master eligibility is revalidated inside the write transaction.
  SQLite-to-NetworkX mutation synchronization is serialized, and application
  advisory locks are released on every lifespan failure path.
- Project Detail and Print Log paginate GCode/SlicedFile inventories and
  retain complete inventories after file registration.
- Migration identifies duplicate/different source relationships as auditable
  conflicts without mutation.
- Final validation: backend Ruff and 233 pytest tests passed with 96% coverage;
  frontend type-check, lint, build, and 173 Vitest tests passed with 95%+
  coverage; strict validation passed for both OpenSpec changes; final
  independent review reported no unresolved findings.

The live migration remains a separate explicit operator action.

## Live database safety

- **No live migration has been applied.**
- Verified rollback backup:
  `data/lineage.db.pre-provenance-migration-20260907T005357Z`
- The live database must be copied with SQLite-native backup semantics, never
  a filesystem copy while active.
- The unrelated user-owned `openspec/TODO.md` edit must remain unstaged and
  unmodified.

## Repository state

- Branch: `copilot/update-print-lineage-provenance`
- PR: #27 targeting `dev`
- The implementation, documentation, rehearsal, and PR validation are
  complete. Live migration remains a separately authorized operation.
