# Data Model

Quick reference for the `print-lineage` graph: what node types exist, what
edge types connect them, and how they're physically stored. This is the
ground truth for execution provenance (including the
`add-make-project-lifecycle` build-planning slice). See
[`workflows.md`](./workflows.md) for how the UI creates this data step by step.

## At a glance

The graph has two kinds of edges:

- **Lineage / derivation edges** — followed by lineage traversal
  (`GET /nodes/{id}/lineage`) and the Project Detail lineage graph view. These
  represent "this artifact was produced from that artifact."
- **Organizational / planning edges** — NOT followed by lineage traversal.
  These represent grouping, references, and build-plan structure, not
  derivation.

```mermaid
erDiagram
    SourceLink ||--o{ CADFile : "SPAWNED"
    CADFile ||--o{ SlicedFile : "SLICED_TO"
    SlicedFile ||--o{ PrinterProject : "PART_OF"
    PrinterProject ||--o{ GCodeFile : "SPAWNED"
    SlicedFile ||--o{ GCodeFile : "EXPORTED_TO"
    GCodeFile ||--o{ Print : "PRINTED_AS"
    Print }o--o{ FilamentSpool : "USED_SPOOL"

    Project ||--o{ PrinterProject : "INCLUDES"
    Project ||--o{ SourceLink : "REFERENCES"
    Project ||--o{ DocFile : "DOCUMENTED_BY"

    BuildPart }o--|| Project : "REALIZED_BY"
    BuildPart ||--o{ PlannedBoard : "REQUIRES_BOARD (sequence)"
    BuildPart }o--o{ SlicedFile : "REFERENCES"
    PlannedBoard ||--|| GCodeFile : "TARGETS"
    Print }o--o| PlannedBoard : "SATISFIES_PLAN"
```

> Mermaid `erDiagram` cardinality notation used above: `||` = exactly one,
> `o{` = zero-or-many, `o|` = zero-or-one. Directionality (which side is
> "from" vs "to") isn't expressible in this notation — see the tables below
> for exact `from_type --[EDGE_TYPE]--> to_type` direction.

## Node types

All nodes share a common envelope (`id`, `type`, `label`, `tags`, `path`,
`path_hash`, `created_at`, `updated_at`) plus a type-specific `meta` JSON
blob. Source: `tools/print-lineage/src/lineage/models.py`.

| Node type | Represents | Key `meta` fields |
|---|---|---|
| `Project` | Top-level organizer for a build (e.g. "RC Car Body Kit") | `description`, `status` (planned/in_progress/blocked/paused/complete), `thumbnail_path`, `notes` |
| `BuildPart` | A printable component/part within a project | `description`, `notes` |
| `PlannedBoard` | One required, ordered plate to print for a part | `notes` |
| `SourceLink` | Where a design was found (URL) | `url`, `local_path`, `title`, `author`, `site`, `downloaded_at` |
| `CADFile` | Source design file | `format`, `software`, `version`, `dimensions_mm`, `notes` |
| `SlicedFile` | Slicer master/project (`.3mf`, `.chitubox`, etc.) | `format`, `slicer`, `slicer_version`, `printer_profile`, `filament_type`, `filament_color`, `layer_height_mm`, `infill_pct`, `supports`, `notes` |
| `PrinterProject` | Named set of print plates (legacy grouping concept) | `description`, `printer`, `notes` |
| `GCodeFile` | Printer-ready output exported from a slicer master (`.gcode`) | `format`, `printer`, `filament_material`, `filament_color`, `layer_height_mm`, `nozzle_size_mm`, `estimated_time_s`, `filament_g`, `nozzle_temp_c`, `bed_temp_c`, `notes` |
| `DocFile` | Assembly instructions, guides, datasheets | `doc_type`, `title`, `notes` |
| `Print` | Record of an actual physical print attempt | `date`, `printer`, `actual_time_s`, `planned_time_s`, `result` (success/fail/partial), `notes`, `photo_paths` |
| `FilamentSpool` | A physical filament spool | `brand`, `material`, `color`, `color_hex`, `diameter_mm`, `kg_total`, `kg_remaining`, `purchase_date`, `notes`, `spool_index` |

## Edge types

### Lineage / derivation edges (followed by lineage traversal)

| Edge | From → To | Cardinality | Meaning |
|---|---|---|---|
| `SPAWNED` | `SourceLink → CADFile` | 1:many | A downloaded source produced one or more CAD files |
| `DERIVED_FROM` | `CADFile → SourceLink` | many:1 | Inverse-direction alternative to `SPAWNED` (schema-level only; not currently created by the shipped UI) |
| `SLICED_TO` | `CADFile → SlicedFile` | many:many | One or more CAD files feed a sliced project (mixed-source plates) |
| `PART_OF` | `SlicedFile → PrinterProject` | many:1 | A slicer project belongs to a named print-plate grouping |
| `SPAWNED` | `PrinterProject → GCodeFile` | 1:many | A printer project spawns individual plate exports |
| `EXPORTED_TO` | `SlicedFile → GCodeFile` | 1:many; each GCodeFile has at most one SlicedFile source | A slicer master explicitly exported a printer-ready G-code output |
| `PRINTED_AS` | `GCodeFile → Print` | 1:many; each Print has at most one execution GCodeFile | A printer-ready G-code output can have multiple physical print attempts |
| `USED_SPOOL` | `Print → FilamentSpool` | 1:many (`props.sequence` orders multi-spool prints) | Which physical spool(s) were consumed |

Source: `tools/print-lineage/src/lineage/graph.py` (the traversal edge-type
allowlist) and `openspec/specs/print-lineage/spec.md`.

### Organizational / planning edges

These edges are not followed by lineage traversal, except `PART_OF` from
`Print` to `Project`: it is an organizational grouping but appears in the
traversal allowlist in `graph.py`.

| Edge | From → To | Cardinality | Meaning |
|---|---|---|---|
| `INCLUDES` | `Project → PrinterProject` | 1:many | Project groups one or more named print-plate sets |
| `REFERENCES` | `Project → SourceLink` | 1:many (`props.role`: inspiration/base/remix) | Project cites a reference/inspiration link |
| `DOCUMENTED_BY` | any node → `DocFile` | 1:many | Attaches guides/instructions to any node |
| `REALIZED_BY` | `BuildPart → Project` | many:1 | A part belongs to (is realized by) a project |
| `REQUIRES_BOARD` | `BuildPart → PlannedBoard` | 1:many, ordered by `props.sequence` | A part's ordered list of required boards |
| `TARGETS` | `PlannedBoard → GCodeFile` | 1:1 | The exact printer-ready output this planned board requires |
| `REFERENCES` | `BuildPart → SlicedFile` | many:many | `.3mf` master(s) attached to a part. They do not affect burndown; during provenance backfill, an existing reference is authoritative only when paired with that part's board targeting the G-code output. |
| `SATISFIES_PLAN` | `Print → PlannedBoard` | many:1 (0 or 1 per print) | A logged print fulfills a specific planned board |
| `PART_OF` | `Print → Project` | many:1 | Groups a logged print under its project. This organizational edge is nevertheless followed by lineage traversal because `PART_OF` is in the `graph.py` traversal allowlist. |

Source: `tools/print-lineage/src/lineage/api.py` (`_project_build_plan`,
`_planned_board_log_context`, `delete_node`),
`tools/print-lineage-ui/src/pages/ProjectDetail.tsx`,
`tools/print-lineage-ui/src/pages/PrintLog.tsx`, and
`openspec/changes/add-make-project-lifecycle/design.md`.

### Provenance backfill/audit only

The offline `migrate-print-execution-model` command backfills missing canonical
`SlicedFile --EXPORTED_TO--> GCodeFile` edges. It does **not** reinterpret
canonical `GCodeFile --PRINTED_AS--> Print` records or
`PlannedBoard --TARGETS--> GCodeFile` records as legacy data, and it never
retargets, reverses, or deletes those edges.

A GCodeFile is safe to backfill only when exactly one SlicedFile is proven by
this existing topology:

```text
BuildPart --REQUIRES_BOARD--> PlannedBoard --TARGETS--> GCodeFile
BuildPart --REFERENCES--> SlicedFile
```

The reference is authoritative only for this paired planned-board-output
backfill. The migration deduplicates shared GCodes and does not use labels,
paths, timestamps, directories, or other contextual clues. Missing or multiple
candidate masters remain unchanged and are reported for audit. A structurally
proven candidate also remains unchanged as a `conflict` finding when the
GCodeFile already has an `EXPORTED_TO` edge from a different SlicedFile; the
matching existing source alone is `already_linked`.

## Build-plan completion logic

- A `PlannedBoard` is **completed** if and only if at least one `Print` node
  links to it via `SATISFIES_PLAN` **and** that print's `meta.result ==
  "success"` **and** its `GCodeFile --PRINTED_AS--> Print` edge starts at
  the board's `TARGETS` GCodeFile (`fail`/`partial` prints do not complete a
  board).
- This execution identity is **result-sensitive**. A planned print with
  `result = success` must retain the board's target GCodeFile as its
  `PRINTED_AS` source. A `fail` or `partial` planned attempt records what
  actually ran; it may retain or be edited to a different GCodeFile without
  completing the board. Changing such an attempt to `success` requires its
  execution GCodeFile to be the board target.
- Editing an existing Print's execution GCodeFile and final `result` is one
  **atomic server operation**, not independent metadata and edge writes. The
  server validates the proposed final pair before changing storage: a
  `success` linked through `SATISFIES_PLAN` must use that board's `TARGETS`
  GCodeFile, while `fail` and `partial` may use another actual GCodeFile. If
  validation fails, the operation preserves the Print's existing metadata and
  `PRINTED_AS` edge unchanged.
- A `BuildPart` is complete when all of its `PlannedBoard`s are complete.
- A `Project`'s build-plan totals aggregate across all of its parts.
- `BuildPart --REFERENCES--> SlicedFile` links do not complete work or factor
  into burndown. Their one migration-specific authority is proving a master
  for a GCodeFile targeted by a board belonging to that same BuildPart.

## Physical storage (SQLite)

Source: `tools/print-lineage/src/lineage/db.py`.

- **`nodes`** — `id` (PK), `type`, `label`, `meta` (JSON text, default `{}`),
  `tags`, `path`, `path_hash`, `created_at`, `updated_at`. Indexed on `type`
  and `path_hash`.
- **`edges`** — `id` (PK), `from_id` / `to_id` (FK → `nodes.id`, `ON DELETE
  CASCADE`), `edge_type`, `props` (JSON text, default `{}`). Indexed on
  `from_id` and `to_id`.
- **`nodes_fts`** — FTS5 virtual table over `label` + `tags`, kept in sync via
  triggers, backing full-text search.
- Connections run with `PRAGMA foreign_keys=ON` and `journal_mode=WAL`.

**Important cascade nuance:** the `ON DELETE CASCADE` on `edges` only removes
edges that reference the deleted node — it does **not** cascade to delete
other nodes those edges pointed to. For example, deleting a `BuildPart` does
not automatically delete its `PlannedBoard` children at the schema level;
the API layer (`delete_node` in `api.py`) explicitly walks and deletes those
child nodes itself to avoid orphaning them.

In addition to SQLite, the full graph is loaded into an in-memory `networkx`
`DiGraph` on startup and kept in sync with writes, which is what backs
lineage traversal and the graph-viz UI.

## Related docs

- [`workflows.md`](./workflows.md) — step-by-step UI + API flow for creating
  projects, parts, planned boards, and logging prints.
- `openspec/specs/print-lineage/spec.md` — full requirements spec for the
  base lineage tracker.
- `openspec/changes/add-make-project-lifecycle/` — proposal/design docs for
  the build-planning slice (parts, planned boards, burndown).
