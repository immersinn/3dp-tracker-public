# Design: Print Lineage Tracker

## Context

3D printing generates a DAG (directed acyclic graph) of artifacts: a source URL
spawns CAD files; CAD files are sliced into 3mf plates; plates are grouped into
printer projects and exported to per-plate gcode; gcode produces actual prints.
Doc files (assembly PDFs, guides) attach to projects. The lineage is genuinely
a graph — a part can derive from multiple CAD files; a project contains many
plates; a CAD file may be sliced multiple ways.

A top-level `Project` node sits *above* the lineage DAG as a human-meaningful
organizing unit (e.g. "Living Room Organizer", "RC Car Body Kit"). It does not
participate in derivation — it references the entry points of one or more
lineage flows via `INCLUDES`, `REFERENCES`, and `DOCUMENTED_BY` edges. A
single Project can span multiple PrinterProjects (separate build plates for
different sub-assemblies) and multiple SourceLinks (inspiration + remixed
files).

Design constraints:
- MVP: single user, runs locally, no cloud required
- Graph orientation from day 1 (schema must migrate to Neo4j / Cosmos cleanly)
- Searchable: SQL for structured queries, tags for AI/NL grounding
- React UI for easy data entry and lineage navigation

---

## Graph Data Model

### Node Types

| Type | Key fields | Notes |
|------|-----------|-------|
| `Project` | name, description, status (designing/printing/complete/paused), tags, thumbnail_path, notes | Top-level organizer; sits above the lineage DAG |
| `SourceLink` | url, title, author, site (Printables/Thingiverse/etc.), downloaded_at, tags | Root of provenance |
| `CADFile` | path, format (.step/.f3d/.stl/.3mf/etc.), software, version, dimensions_mm, notes | Can also be a raw STL download |
| `SlicedFile` | path, format (.3mf/.chitubox/etc.), slicer, slicer_version, printer_profile, filament_type, layer_height_mm, infill_pct, supports, notes | Output of slicer |
| `PrinterProject` | name, description, printer, tags, created_at | Logical grouping of plates for a single build |
| `GCodeFile` | path, format (.gcode/.bgcode/etc.), printer, estimated_time_s, filament_g, nozzle_temp_c, bed_temp_c, derived_from_plate | One gcode = one plate |
| `DocFile` | path, doc_type (assembly/guide/datasheet/other), title, notes | Assembly PDFs, instructions |
| `Print` | id, date, printer, actual_time_s, result (success/fail/partial), notes, photo_paths | Actual physical output; references FilamentSpool via USED_SPOOL edge |
| `FilamentSpool` | brand, material, color, color_hex, diameter_mm, kg_total, kg_remaining, purchase_date, notes | First-class spool inventory; linked from Print via USED_SPOOL |

### Edge Types

| Edge | From → To | Properties |
|------|-----------|-----------|
| `INCLUDES` | Project → PrinterProject | — |
| `REFERENCES` | Project → SourceLink | role (inspiration/base/remix) |
| `DOCUMENTED_BY` | Project → DocFile | — |
| `SPAWNED` | SourceLink → CADFile | download_date |
| `DERIVED_FROM` | CADFile → CADFile | reason (e.g. "remixed", "repaired") |
| `SLICED_TO` | CADFile → SlicedFile | — |
| `PART_OF` | SlicedFile → PrinterProject | plate_index |
| `EXPORTED_TO` | SlicedFile → GCodeFile | — |
| `PRINTED_AS` | GCodeFile → Print | — |
| `USED_SPOOL` | Print → FilamentSpool | — |

> **Note on DOCUMENTED_BY**: moved from `PrinterProject` to `Project` as the
> primary attachment point. PrinterProject-level docs (e.g. plate-specific
> notes) can still use DOCUMENTED_BY from a PrinterProject node.

> **Migration note**: Node types map 1:1 to Neo4j labels. Edge types map to
> relationship types. SQLite adjacency list uses `(from_id, to_id, edge_type,
> props_json)` — identical semantics, trivial export.

---

## Storage: SQLite + JSON (MVP)

### Why SQLite over file-per-node JSON

- Single file, zero infra, ACID writes
- SQL for structured queries (`SELECT * FROM nodes WHERE type='Print' AND json_extract(meta,'$.result')='success'`)
- Trivial to inspect, backup, and version
- Networkx loads full graph into memory for traversal — acceptable for <10k nodes

### Schema

```sql
CREATE TABLE nodes (
    id       TEXT PRIMARY KEY,   -- uuid4
    type     TEXT NOT NULL,      -- node type enum
    label    TEXT NOT NULL,      -- human display name
    meta     TEXT NOT NULL,      -- JSON blob (type-specific fields)
    tags     TEXT,               -- space-separated for FTS
    path     TEXT,               -- NULL for SourceLink/Print
    path_hash TEXT,              -- sha256 of path, for dedup
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE edges (
    id        TEXT PRIMARY KEY,
    from_id   TEXT NOT NULL REFERENCES nodes(id),
    to_id     TEXT NOT NULL REFERENCES nodes(id),
    edge_type TEXT NOT NULL,
    props     TEXT             -- JSON blob
);

CREATE VIRTUAL TABLE nodes_fts USING fts5(
    id UNINDEXED, label, tags, content='nodes', content_rowid='rowid'
);
```

### In-memory graph

`networkx.DiGraph` loaded on startup from SQLite. All traversal (ancestors,
descendants, shortest path) uses networkx. Writes go to SQLite then update the
in-memory graph.

---

## Backend: Python + FastAPI

Even though the frontend is React/Node.js, the backend stays Python to share
the data layer and scanner with CLI tools.

```
tools/print-lineage/
├── pyproject.toml
├── lineage/
│   ├── db.py          # SQLite init, node/edge CRUD
│   ├── graph.py       # networkx wrapper, traversal queries
│   ├── models.py      # Pydantic schemas for all node/edge types
│   ├── scanner.py     # FS walk → auto-detect file types, upsert nodes
│   ├── api.py         # FastAPI app (nodes, edges, search, lineage endpoints)
│   └── cli.py         # Typer CLI for scan, add, query
└── tests/
```

### Key API endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/nodes` | List/filter nodes by type, tag, search |
| POST | `/nodes` | Create node |
| GET | `/nodes/{id}` | Get node + edges |
| GET | `/nodes/{id}/lineage` | Full ancestor/descendant subgraph |
| POST | `/edges` | Create edge |
| GET | `/search?q=` | FTS over label + tags |
| POST | `/scan` | Trigger FS scan on a directory |
| GET | `/projects` | List PrinterProjects with summary |

---

## Frontend: React + Vite (Node.js dev server)

```
tools/print-lineage/frontend/
├── package.json
├── src/
│   ├── App.tsx
│   ├── pages/
│   │   ├── Projects.tsx     # project list + entry form
│   │   ├── Lineage.tsx      # graph viz (react-flow or vis-network)
│   │   ├── Search.tsx       # search → file navigation
│   │   └── PrintLog.tsx     # actual prints list + entry form
│   ├── components/
│   │   ├── NodeCard.tsx
│   │   ├── MetaForm.tsx     # dynamic form per node type
│   │   └── LineageGraph.tsx
│   └── api/client.ts        # typed fetch wrapper
```

**Graph visualization**: `react-flow` (lightweight, no canvas issues). Nodes
colored by type. Click node → detail panel with metadata + quick-add edge.

---

## File Scanner

Heuristics by extension:

| Extensions | Detected as |
|-----------|-------------|
| .step .stp .f3d .fusion .FCStd | CADFile |
| .stl .obj .3mf (not sliced) | CADFile |
| .3mf (with slicer metadata) .chitubox .lys | SlicedFile |
| .gcode .bgcode .nc | GCodeFile |
| .pdf | DocFile |

Scanner walks a root directory, computes `sha256(path)` for dedup, extracts
metadata where possible (gcode header parsing for temps/time, 3mf XML for
slicer settings), and upserts nodes. Edges are NOT auto-inferred by scanner —
user confirms/creates edges via UI.

---

## Decisions

**SQLite over TinyDB / plain JSON**
TinyDB is pure Python but has no FTS and poor query ergonomics. Plain JSON
requires hand-rolling indexes. SQLite gives FTS5, JSON extraction, and ACID for
free. Migration to Neo4j: export nodes/edges to CSV → `neo4j-admin import`.

**FastAPI over Flask**
Pydantic models serve double duty as API schemas and internal data models.
Async is available if scanner becomes slow.

**react-flow over vis-network / D3**
react-flow is React-native, typed, and handles large graphs with virtualization.
vis-network is imperative/jQuery-era. D3 requires too much custom code for MVP.

**Project is not in the derivation chain**
Project nodes use `INCLUDES`/`REFERENCES`/`DOCUMENTED_BY` — organizational
edges, not derivation. This keeps lineage traversal clean: `get_ancestors` /
`get_descendants` follow only derivation edges; Project membership is a
separate query. In Neo4j, these would be different relationship types with
different traversal patterns.

**No auth in MVP**
Single-user, local-only. If shared later, add JWT middleware to FastAPI.

---

## Risks / Trade-offs

| Risk | Mitigation |
|------|-----------|
| Graph grows large (>50k nodes) | networkx RAM usage ~500MB at 50k; add pagination to lineage queries; migrate graph ops to SQLite recursive CTEs |
| Scanner misclassifies files | Extension heuristics + manual override in UI; scanner results are always "suggestions" requiring user confirm |
| Schema drift as new file types emerge | `meta` is a JSON blob — add new fields without migration; add `node_schema_version` field |
| react-flow lineage gets cluttered | Default to depth-limited traversal (±3 hops); full expand on demand |

---

## Open Questions

- Should the scanner watch directories with `watchdog` for live updates, or
  scan-on-demand only? (MVP: on-demand; can add watcher later)
- Filament library: **resolved** — FilamentSpool IS a first-class node. Spool
  is only known at print time. GCodeFile carries a `filament_spec` field
  (intended material + color, parseable from filename). Print links to the
  actual spool via USED_SPOOL edge.
- Photo storage for prints: embed paths or copy to a managed `photos/` dir?
  (MVP: store paths as-is)
