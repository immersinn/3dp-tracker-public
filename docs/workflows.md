# Workflows

Step-by-step walkthrough of how the print-lineage UI drives the graph
described in [`data-model.md`](./data-model.md), covering project creation,
build planning (parts → planned boards), and print logging. Execution uses
`SlicedFile --EXPORTED_TO--> GCodeFile --PRINTED_AS--> Print`; a board targets
the printer-ready `GCodeFile`.

All file/line citations below refer to
`tools/print-lineage-ui/src/` (frontend) and
`tools/print-lineage/src/lineage/` (backend) unless noted otherwise.

## 1. Create a project

```mermaid
flowchart LR
    A["Projects page:\nclick + New Project"] --> B["Fill name / tags / meta\n(description, status, notes)"]
    B --> C["POST /nodes\n{type: Project, label, tags, meta}"]
    C --> D["New Project node created"]
    D --> E["GET /projects refreshes list"]
    E --> F["Click project card →\n/projects/:id (Project Detail)"]
```

- Screen: `pages/Projects.tsx` — the "+ New Project" toggle opens an inline
  create form (`Projects.tsx:75-84`).
- Fields: project name (`label`, required), space-separated tags, and
  metadata via the shared `MetaForm` component (`description`, `status`,
  `notes`) (`components/MetaForm.tsx:1-18`).
- Submit calls `POST /nodes` with `{ type: 'Project', label, tags, meta }`
  (`Projects.tsx:55-64`; backend: `api.py:547-551`).
- The list refetches (`GET /projects`) and the user follows the project
  card's link to `/projects/:id` (`Projects.tsx:34-47, 130-131`).

## 2. Add a BuildPart to a project

```mermaid
flowchart LR
    A["Project Detail:\nclick + Add Build Part"] --> B["Fill part name /\ndescription / notes"]
    B --> C["POST /projects/{project_id}/build-parts\n{label, meta}"]
    C --> D["Backend transaction creates BuildPart +\nREALIZED_BY ownership edge"]
    D --> E["Part appears in\nBuild Plan section"]
```

- Screen: `pages/ProjectDetail.tsx` — "+ Add Build Part" button opens the
  part form (`ProjectDetail.tsx:478-500`).
- Fields: part name (required), description, notes.
- `handleCreatePart` sends one atomic planning request that creates the
  `BuildPart` and its `BuildPart --REALIZED_BY--> Project` ownership edge:
  `POST /projects/{project_id}/build-parts`.
- The backend's build-plan resolver reads `REALIZED_BY` edges pointing at
  the project to discover its parts (`api.py:366-376`).

## 3. Attach a `.3mf` master reference to a BuildPart

```mermaid
flowchart LR
    A["Project Detail:\nclick + Add master on a part"] --> B["FileBrowseField\naccept .3mf"]
    B --> C{"Filename matches\nan existing SlicedFile?"}
    C -- "no" --> D["Register as new SlicedFile\nPOST /nodes {type: SlicedFile}"]
    C -- "yes" --> E["Select existing SlicedFile"]
    D --> F["POST /edges\nBuildPart --REFERENCES--> SlicedFile"]
    E --> F
    F --> G["Master listed under\nthe part (informational only)"]
```

- Screen: `pages/ProjectDetail.tsx` — "+ Add master" per part
  (`ProjectDetail.tsx:542-560`), using the shared `FileBrowseField` +
  `useFileBrowseRegister` hook (`hooks/useFileBrowseRegister.ts:24-76`,
  `components/FileBrowseField.tsx:25-98`) with `accept=".3mf"` and node type
  `SlicedFile` (`ProjectDetail.tsx:580-593`).
- If the local filename doesn't match an existing `SlicedFile.label`, the
  user can register it inline (`POST /nodes {type: 'SlicedFile', label,
  meta: {}}`, then `GET /nodes?type=SlicedFile`) (`useFileBrowseRegister.ts:
  41-76`).
- Linking the selected/registered file submits `POST /edges` with
  `from_id = part.id`, `to_id = slicedFile.id`, `edge_type = 'REFERENCES'`
  (`ProjectDetail.tsx:298-309`).
- These references do not complete work — see
  [Build-plan completion logic](./data-model.md#build-plan-completion-logic).
  In the offline provenance migration only, an existing reference is
  authoritative evidence when the same part owns a board that targets a
  GCodeFile. It is never used for inference from names, paths, or timestamps.

## 4. Add and reorder PlannedBoards under a BuildPart

```mermaid
sequenceDiagram
    actor User
    participant PD as Project Detail UI state
    participant API as Backend API
    participant DB as SQLite transaction

    User->>PD: Create Project
    PD->>API: Create project request
    API->>DB: INSERT Project
    DB-->>API: Project id
    API-->>PD: Project node
    PD->>PD: Route/state stores project id

    User->>PD: Add component
    PD->>API: Create build part request
    API->>DB: BEGIN IMMEDIATE
    API->>DB: INSERT BuildPart
    API->>DB: INSERT BuildPart REALIZED_BY Project edge
    API->>DB: COMMIT
    DB-->>API: BuildPart id
    API-->>PD: BuildPart
    PD->>PD: load() refreshes buildPlan.parts

    User->>PD: Associate .3mf master with component
    alt Existing SlicedFile selected
        PD->>API: Create BuildPart references SlicedFile edge
        API->>DB: INSERT REFERENCES edge
    else New .3mf master registered
        PD->>API: Create SlicedFile request
        API->>DB: INSERT SlicedFile master
        API-->>PD: SlicedFile id
        PD->>API: Create BuildPart references SlicedFile edge
        API->>DB: INSERT REFERENCES edge
    end
    API-->>PD: Reference write succeeds
    PD->>PD: load() populates part.sliced_file_references

    User->>PD: Open Add board and select GCode output
    alt No master reference
        PD-->>User: Block submission: add a .3mf master first
    else One or more master references
        alt One master reference
            PD->>PD: Show sole master without source chooser
        else Multiple master references
            PD->>PD: Require selected source_sliced_file_id
        end
        PD->>API: Create planned board request
        PD->>API: Send target, source, sequence, label, and metadata
        API->>API: Auto-select sole master or validate supplied selection
        API->>DB: BEGIN IMMEDIATE
        DB->>DB: Validate part reference, source uniqueness, and sequence
        DB->>DB: INSERT PlannedBoard
        DB->>DB: INSERT BuildPart REQUIRES_BOARD PlannedBoard edge
        DB->>DB: INSERT PlannedBoard TARGETS GCodeFile edge
        alt Matching source edge exists
            DB->>DB: Reuse existing EXPORTED_TO edge
        else No source edge exists
            DB->>DB: Create SlicedFile exported to GCodeFile edge
        end
        DB->>DB: COMMIT
        DB-->>API: Board and edges
        API-->>PD: PlannedBoardCreated
        PD->>PD: Reset form and load ordered board
    end
    Note over PD,DB: Canonical execution uses EXPORTED_TO, PRINTED_AS, and TARGETS edges
```

- Screen: `pages/ProjectDetail.tsx` — "+ Add board" per part, using the
  shared `FileBrowseField`/`useFileBrowseRegister` pattern to select or
  register a `GCodeFile` (`.gcode`).
- Sequence is computed by `nextBoardSequence(part)` = `max(existing board
  sequence) + 1` — **not** `boards.length + 1`, so it stays correct even
  after a board has been deleted from the middle of the sequence
  (`ProjectDetail.tsx:254-256`).
- `handleAddBoard` sends one atomic planning request that creates the
  `PlannedBoard`, its `BuildPart --REQUIRES_BOARD(sequence=n)--> PlannedBoard`
  edge, and its `PlannedBoard --TARGETS--> GCodeFile` edge together. The
  transaction reuses a matching source edge, creates one only when the GCode
  has no source, and rejects a different existing SlicedFile source:
  `POST /build-parts/{part_id}/planned-boards`.
- Reordering (`swapBoardSequence`) sends one
  `PATCH /build-parts/{part_id}/board-order` request; the backend atomically
  swaps the two existing `REQUIRES_BOARD` sequence values in one transaction.

## 5. Log a print against a PlannedBoard (board-targeted entry)

```mermaid
sequenceDiagram
    actor User
    participant PD as Project Detail
    participant PL as Print Log page
    participant API as Backend API

    User->>PD: Click "Log print" on a planned board
    PD->>PL: Navigate to /prints?plannedBoardId=<id>
    PL->>API: GET /planned-boards/{id}/log-context
    API-->>PL: project/part/GCodeFile labels + ids
    PL->>PL: Prefill project, GCodeFile, planned board
    PL->>PL: Lock board-target GCodeFile for a new planned print
    Note over PL: An existing planned-print edit submits<br/>its final result and execution GCode together<br/>to one atomic server operation
    User->>PL: Fill actual/planned time, filaments, date, result, notes and Save
    PL->>API: POST /nodes {type: Print, meta}
    PL->>API: POST /edges GCodeFile --PRINTED_AS--> Print
    PL->>API: POST /edges Print --USED_SPOOL--> FilamentSpool (each)
    PL->>API: POST /edges Print --PART_OF--> Project
    PL->>API: POST /edges Print --SATISFIES_PLAN--> PlannedBoard
    API-->>PL: Board marked complete only for a successful target GCodeFile
```

- The "Log print" link on a planned board row navigates to
  `/prints?plannedBoardId=<board_id>` (`ProjectDetail.tsx:710-719`).
- `PrintLog.tsx` reads the `plannedBoardId` query param and fetches
  `GET /planned-boards/{id}/log-context` (`PrintLog.tsx:261-303`; backend
  `api.py`), which returns the planned board's label plus its
  project/build-part/GCodeFile context.
- The form prefills `plannedBoardId`, `projectId`, `gcodeFileId` from that
  context. For a **new** board-targeted entry, its GCodeFile field is locked
  to the board target. Editing is deliberately **result-sensitive**:
  a planned print whose result is `success` is locked to the board target,
  while a `fail` or `partial` planned attempt can retain or change its
  `PRINTED_AS` GCodeFile to record what actually ran. If a linked attempt is
  changed to `success`, its execution GCodeFile must be the board target. An
  existing-print edit submits that final result and execution GCodeFile to one
  atomic server operation; the API validates the final pair and the UI must
  not bypass it with separate metadata or edge writes.
- On submit (`performSave`), the print is created and edges are created in
  order: `PRINTED_AS` (GCodeFile→Print), `USED_SPOOL` (Print→FilamentSpool,
  per spool), `PART_OF` (Print→Project), `SATISFIES_PLAN`
  (Print→PlannedBoard).
- Board completion is **not** set directly by the UI — the backend derives
  it from whether any `SATISFIES_PLAN`-linked print has `meta.result ==
  "success"` and was `PRINTED_AS` the board's target GCodeFile
  (`_successful_prints_for_board`; rollup in `api.py`).

### Editing an existing planned Print's execution and result

The existing-print execution-update contract uses one server operation for the
final `result` and execution `GCodeFile`, so a rejected update cannot leave a
changed `Print.meta` with an old or deleted `PRINTED_AS` edge.

```mermaid
sequenceDiagram
    actor User
    participant PL as Print Log page
    participant API as Execution-update operation
    participant DB as SQLite transaction

    User->>PL: Edit planned Print and choose final result and GCodeFile
    PL->>API: PATCH /prints/{id}/execution with gcode_file_id and meta.result
    API->>DB: BEGIN IMMEDIATE
    DB->>DB: Read current Print, PRINTED_AS, SATISFIES_PLAN, and TARGETS
    DB->>DB: Validate the proposed final result/GCode pair
    alt success paired with a non-target GCode
        DB->>DB: ROLLBACK without changing Print.meta or PRINTED_AS
        API-->>PL: Show validation error and retain form and displayed record
    else valid success, fail, or partial update
        DB->>DB: Update Print metadata and replace PRINTED_AS only if needed
        DB->>DB: COMMIT
        API-->>PL: Updated Print and execution provenance
    end
```

- A `success` linked to a board must use its `TARGETS` GCodeFile. A `fail` or
  `partial` may retain or select another GCodeFile to record what ran.
- The server validates before it mutates. On validation failure, the complete
  prior Print metadata and its `PRINTED_AS` relationship remain intact; the UI
  displays the error rather than trying a compensating edge rewrite.

## 6. Generic print-log flow (no planned board)

- Opening `/prints` with no `plannedBoardId` query param skips the
  log-context fetch entirely — the form starts blank (`PrintLog.tsx:
  261-270`).
- The user manually selects project, GCodeFile execution artifact, and
  filament spool(s); the GCodeFile field is **not** locked, since
  `plannedBoardContext` is unset. The form displays its linked SlicedFile
  master as provenance context.
- The same save path applies — `PRINTED_AS`, `USED_SPOOL`, `PART_OF` edges
  are always created; `SATISFIES_PLAN` is only created if the user
  explicitly links a planned board from this form.
- This is still the primary flow for prints that aren't tied to a build
  plan at all (standalone prototypes, one-off prints, etc.).

## 7. Burndown / completion display

- Shown on Project Detail's Build Plan section as top-level `Boards:
  complete / total` and `Parts: complete / total` counters
  (`ProjectDetail.tsx:430-437`), plus a per-part `complete_boards /
  total_boards` count and a `Done`/`Pending` badge per board
  (`ProjectDetail.tsx:650-704`).
- All of this is sourced from a single call to `GET /projects/{id}/
  build-plan` (client: `api/client.ts:180-184`; backend: `api.py:366-467`),
  which returns a `BuildPlanSummary` → `parts[]` → `boards[]` tree, each
  board carrying its GCodeFile target, `sequence`, `completed`,
  `successful_print_id`, and `successful_print_label`.

## 8. Backfill planned-board GCode provenance

Use the offline `migrate-print-execution-model` command to add missing
`SlicedFile --EXPORTED_TO--> GCodeFile` provenance to an existing database
(`migration.py`; CLI in `cli.py`). It is conservative: it only ever **adds**
source edges. Nodes and the canonical `GCodeFile --PRINTED_AS--> Print` and
`PlannedBoard --TARGETS--> GCodeFile` edges are never retargeted, reversed, or
deleted.

### How candidates are proven

Every GCodeFile with a board `TARGETS` edge or a `PRINTED_AS` edge is
inventoried. Its only authoritative SlicedFile candidates are those reached
structurally through
`BuildPart --REQUIRES_BOARD--> PlannedBoard --TARGETS--> GCodeFile` and the
same BuildPart's `--REFERENCES--> SlicedFile` edge. Labels, paths,
timestamps, and directories are never used to infer a match.

| Classification | Meaning | Action on apply |
| --- | --- | --- |
| `added` | Exactly one candidate; no source edge exists | Add one `EXPORTED_TO` edge |
| `already_linked` | Exactly one candidate, already the sole source | None |
| `unresolved` | No candidate (for example, a print-only GCodeFile with no planned board) | None; reported as a finding |
| `ambiguous` | More than one candidate | None; reported as a finding |
| `conflict` | One candidate, but a different or duplicate source edge exists | None; reported as a finding |

### Procedure

1. **Stop the API first.** Stop every API process using the database. A
   current API holds `<resolved-db-path>.app.lock`, which the apply step also
   requires; older APIs may not hold the lock, so do not rely on it alone.
2. **Inventory without writes.** From `tools/print-lineage`, run:
   ```bash
   lineage migrate-print-execution-model --db /path/to/lineage.db
   lineage migrate-print-execution-model --db /path/to/lineage.db --json
   ```
   The default dry-run is read-only: it creates no lock, backup, journal, or
   database file. Review each record's classification, candidate IDs, edge
   evidence, and proposed action, and keep the JSON report. Record the
   database's pre-apply node and edge counts (see step 4) and the report's
   `summary.added` value.
3. **Apply only after review.** With the API still stopped, run:
   ```bash
   lineage migrate-print-execution-model --db /path/to/lineage.db --yes
   ```
   Apply acquires the app lock, creates a timestamped sibling SQLite backup
   (`<db>.backup-<UTC timestamp>`), verifies the backup's integrity and
   `nodes`/`edges` counts, then re-inventories and adds every `added` edge in
   one `BEGIN IMMEDIATE` transaction. Confirm the output ends with
   `Applied. Verified backup: <path>` and retain that path.
4. **Verify counts.** Before restarting the API, check integrity and counts:
   ```bash
   sqlite3 /path/to/lineage.db <<'SQL'
   PRAGMA integrity_check;
   SELECT COUNT(*) AS nodes FROM nodes;
   SELECT COUNT(*) AS edges FROM edges;
   SELECT edge_type, COUNT(*) FROM edges
   WHERE edge_type IN
     ('EXPORTED_TO', 'PRINTED_AS', 'TARGETS', 'REFERENCES', 'REQUIRES_BOARD')
   GROUP BY edge_type ORDER BY edge_type;
   SQL
   ```
   Integrity must be `ok`. Compared with the pre-apply counts, the node count
   must be unchanged, total edges and `EXPORTED_TO` edges must each grow by
   exactly the reviewed `added` count, and all other listed edge types must be
   unchanged. Rerunning the dry-run should now report those records as
   `already_linked`.
5. **Interpret the exit code.** `0` means no findings; `2` means
   `unresolved`, `ambiguous`, or `conflict` findings remain, not that an
   apply failed. `1` means an operational failure, such as a validation,
   backup, or transaction error; a failed transaction is rolled back. `3`
   means lock contention, before any backup or database mutation.
6. **Roll back if post-apply verification fails.** Keep the API and any
   other database users stopped. Preserve the failed database, any SQLite
   sidecar files, and the reports as evidence. Restore the verified backup
   without reusing the failed database's sidecars. Check integrity and
   confirm the pre-apply counts before restarting the known-good deployment.
7. **Repair residual findings deliberately.** For `unresolved`, `ambiguous`,
   or `conflict` records, use the reported IDs and edge evidence to make an
   explicit, separately reviewed correction to the relevant
   BuildPart/PlannedBoard/GCodeFile/SlicedFile relationships, then rerun the
   dry-run and apply. Records whose relationship cannot be proved are left as
   findings; never delete or guess them.

## Related docs

- [`data-model.md`](./data-model.md) — full ER diagram, node/edge reference
  tables, physical SQLite schema, and completion-logic details referenced
  throughout this walkthrough.
- [`../openspec/changes/archive/2026-09-07-update-print-lineage-provenance/migration-handoff.md`](../openspec/changes/archive/2026-09-07-update-print-lineage-provenance/migration-handoff.md)
  — archived runbook for the original production rollout of the Section 8
  migration, including its dataset-specific approval gate and expected counts.
- [`../openspec/changes/archive/2026-08-29-add-make-project-lifecycle/walkthrough.md`](../openspec/changes/archive/2026-08-29-add-make-project-lifecycle/walkthrough.md)
  — archived hands-on manual QA script covering these same flows against a
  real sample project, including known limitations.
