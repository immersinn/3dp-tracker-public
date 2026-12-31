# Production Migration Handoff: Planned-Board GCode Provenance

## Purpose and authorization boundary

This runbook applies the delivered, additive provenance backfill to an
existing print-lineage SQLite database. It creates only structurally proven:

```text
SlicedFile (.3mf) --EXPORTED_TO--> GCodeFile (.gcode)
```

It does **not** retarget, reverse, or delete any existing:

```text
GCodeFile --PRINTED_AS--> Print
PlannedBoard --TARGETS--> GCodeFile
```

The production database has not been migrated. Run this procedure only during
an approved maintenance window. Do not alter the data manually before,
during, or after this procedure.

## What the migration proves

For a GCodeFile, the only acceptable source proof is both of these paths
sharing the **same** BuildPart:

```text
BuildPart --REQUIRES_BOARD--> PlannedBoard --TARGETS--> GCodeFile
BuildPart --REFERENCES--> SlicedFile
```

Exactly one distinct SlicedFile candidate is required. File names, paths,
directories, timestamps, labels, and other metadata are never evidence for a
source relationship.

| Inventory classification | Meaning | Action |
|---|---|---|
| `added` | Exactly one candidate and no existing source edge | Add the source edge during apply |
| `already_linked` | Exactly one candidate and matching source exists | No change |
| `unresolved` | No structurally proven candidate | Leave unchanged and audit |
| `ambiguous` | More than one structurally proven candidate | Leave unchanged and audit |
| `conflict` | A different or duplicate source-edge state exists | Leave unchanged and audit |

## Preconditions

1. Use the checked-out branch/version that includes this change:
   `copilot/update-print-lineage-provenance` at or after
   `3b4e4737a364b64e2a05be3e396b252afbcdf67e`.
2. Identify the exact target database path. For the current environment, it
   is `data/lineage.db`.
3. Stop **every** API process and other client that can write to that
   database. Both older APIs, which do not use this migration lock, and the
   current API must be stopped before apply.
4. Run commands from `tools/print-lineage` with the project environment
   available. Never use filesystem `cp` to copy an active SQLite database.
5. Preserve the existing verified pre-migration backup:
   `data/lineage.db.pre-provenance-migration-20260907T005357Z`.
   The migration also creates and verifies a new timestamped sibling backup
   immediately before any database write.

## Stage 1: Read-only inventory

Run the human-readable and machine-readable inventories before applying:

```bash
cd tools/print-lineage
lineage migrate-print-execution-model --db ../../data/lineage.db
lineage migrate-print-execution-model --db ../../data/lineage.db --json \
  > ../../migration-inventory-before.json
```

The default invocation is read-only. It creates no database, lock, backup, or
journal artifact.

Review every JSON record before proceeding:

1. Confirm every `added` record has exactly one
   `candidate_sliced_files` entry.
2. Confirm its `evidence` contains paired `REQUIRES_BOARD`, `TARGETS`, and
   `REFERENCES` relationships for one BuildPart.
3. Confirm the record has no conflicting source relationship.
4. Confirm every `unresolved`, `ambiguous`, and `conflict` record is
   intentionally unchanged.

Do not apply if an `added` record lacks that structural proof. Resolve the
underlying component-plan relationships in a separate reviewed change, then
repeat this inventory.

## Stage 2: Current HDRY approval gate

For the current HDRY dataset, the dry-run must establish these exact
acceptance criteria:

| Check | Expected |
|---|---:|
| Nodes before apply | 231 |
| Total edges before apply | 356 |
| `SlicedFile --EXPORTED_TO--> GCodeFile` before apply | 0 |
| Safe unique source links | 53 |
| `BuildPart --REFERENCES--> SlicedFile` | 7 |
| `BuildPart --REQUIRES_BOARD--> PlannedBoard` | 63 |
| `PlannedBoard --TARGETS--> GCodeFile` | 63 |
| `GCodeFile --PRINTED_AS--> Print` | 59 |
| Print-only no-candidate GCodes | 24 |

The 53 expected additions resolve to the following master/output groups:

| Master SlicedFile | Unique GCode outputs |
|---|---:|
| `023022_HDRY_System_V3__Module_1.3mf` | 22 |
| `023030_HDRY_System_V3__Module_2.3mf` | 14 |
| `023037_HDRY_System_V3__Doors.3mf` | 7 |
| `023113_HDRY_System_V3__Dryer__Extras.3mf` | 6 |
| `110520_HDRY_System_V3__AMS__Hydra__Rollers.3mf` | 4 |

The 24 print-only GCodeFiles have no candidate under the proof rule. They are
expected residual audit records, not failures to repair by inference.

## Stage 3: Apply

With the API still stopped and the inventory approved, run:

```bash
cd tools/print-lineage
lineage migrate-print-execution-model --db ../../data/lineage.db --yes \
  --json > ../../migration-apply-report.json
```

The command acquires `<resolved-db-path>.app.lock`, creates and verifies a
timestamped SQLite-native sibling backup, then inserts all safe source edges
in one `BEGIN IMMEDIATE` transaction. It prints the exact backup path as:

```text
Applied. Verified backup: <path>
```

Record that exact path with the apply report. Do not delete it until rollout
is accepted and the normal backup-retention period has elapsed.

An exit code of `2` is expected for the current HDRY database: apply succeeds,
but the 24 deliberately unresolved GCodes remain in the report.

| Exit code | Meaning | Operator action |
|---|---|---|
| `0` | Apply/dry run completed with no residual findings | Continue to validation |
| `1` | Database validation, backup, or transaction failure | Do not start the API; use rollback if any write occurred |
| `2` | Completed with unresolved, ambiguous, or conflict findings | Validate additions; retain and triage the findings |
| `3` | Migration app-lock contention | Confirm all API instances are stopped, then rerun |

## Stage 4: Post-apply validation

While the API remains stopped, validate SQLite integrity and expected counts:

```bash
sqlite3 ../../data/lineage.db <<'SQL'
PRAGMA integrity_check;
SELECT COUNT(*) AS nodes FROM nodes;
SELECT COUNT(*) AS edges FROM edges;
SELECT
  source.type || ' --' || e.edge_type || '--> ' || target.type AS relationship,
  COUNT(*) AS count
FROM edges AS e
JOIN nodes AS source ON source.id = e.from_id
JOIN nodes AS target ON target.id = e.to_id
WHERE (source.type = 'SlicedFile'
       AND e.edge_type = 'EXPORTED_TO'
       AND target.type = 'GCodeFile')
   OR (source.type = 'GCodeFile'
       AND e.edge_type = 'PRINTED_AS'
       AND target.type = 'Print')
   OR (source.type = 'PlannedBoard'
       AND e.edge_type = 'TARGETS'
       AND target.type = 'GCodeFile')
   OR (source.type = 'BuildPart'
       AND e.edge_type IN ('REFERENCES', 'REQUIRES_BOARD'))
GROUP BY relationship
ORDER BY relationship;
SQL
```

Accept the rollout only when the following all hold:

| Check | Expected after apply |
|---|---:|
| `PRAGMA integrity_check` | `ok` |
| Nodes | 231 |
| Total edges | 409 |
| `SlicedFile --EXPORTED_TO--> GCodeFile` | 53 |
| `BuildPart --REFERENCES--> SlicedFile` | 7 |
| `BuildPart --REQUIRES_BOARD--> PlannedBoard` | 63 |
| `PlannedBoard --TARGETS--> GCodeFile` | 63 |
| `GCodeFile --PRINTED_AS--> Print` | 59 |

Run the migration a second time as a read-only idempotency check:

```bash
cd tools/print-lineage
lineage migrate-print-execution-model --db ../../data/lineage.db --json \
  > ../../migration-inventory-after.json
```

It must propose **zero** `added` source edges. The residual 24 unresolved
records may remain.

Restart the current API only after the SQLite checks pass. Then confirm the
Project Detail and Print Log views retain their existing board targets and
print execution relationships, while planned GCodes show their master `.3mf`
source links. The API can be checked without mutation through:

```bash
curl --fail http://localhost:8000/nodes?limit=1
```

## Rollback

Rollback is required if integrity fails, counts differ from the acceptance
criteria, a supposed canonical relationship was altered, or the API cannot
read the database after restart.

1. Stop the entire stack and verify no process holds the database.
2. Retain the failed apply report and the exact verified sibling backup path
   printed by the migration.
3. Restore that backup with SQLite, not a filesystem copy:

   ```bash
   sqlite3 /path/to/lineage.db ".restore /path/to/verified-sibling-backup"
   ```

4. Run the Stage 4 integrity and count queries against the restored database.
   The restored database must return to its recorded pre-apply counts.
5. Deploy the previous known-good application version before restarting the
   API. Keep the failed database and reports as incident evidence; do not
   manually delete, retarget, or reverse individual relationships.

## Residual-record handling

Do not force completion of `unresolved`, `ambiguous`, or `conflict` records.
For each record, retain its JSON evidence and create a separately reviewed
data-correction decision if the component-plan relationships themselves are
wrong. Only rerun this migration after a single source can be proven by the
structural rule and no different or duplicate source edge remains.

## References

- [`design.md`](./design.md) — normative candidate, conflict, and safety
  design.
- [`decision-points.md`](./decision-points.md) — approved source topology and
  data-model decisions.
- [`progress.md`](./progress.md) — delivered implementation and rehearsal
  record.
- [`docs/workflows.md`](../../../docs/workflows.md#8-backfill-planned-board-gcode-provenance)
  — concise in-product operator workflow.
