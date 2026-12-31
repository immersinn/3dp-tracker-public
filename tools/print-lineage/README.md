# print-lineage

Graph-oriented lineage tracker for 3D printing projects. Its execution
provenance is `SlicedFile --EXPORTED_TO--> GCodeFile --PRINTED_AS--> Print`;
a `PlannedBoard` targets the printer-ready `GCodeFile`. Artifacts are stored
in SQLite with a FastAPI backend and React frontend.

See [`docs/data-model.md`](../../docs/data-model.md) for the full graph data
model (ER diagram + node/edge reference) and
[`docs/workflows.md`](../../docs/workflows.md) for a step-by-step walkthrough
of the project/part/board/print-log flows.

## Docker quick-start (recommended)

Requires Docker with the Compose plugin.

```bash
# 1. Create your env file
cp tools/.env.example tools/.env

# 2. Build and start both services
cd tools
docker compose up --build
```

- API: http://localhost:8000
- UI:  http://localhost:5173

The host `data/` directory is bind-mounted at `/data` inside the API container.
`data/lineage.db` is created there on first start.

**Scanner note:** file paths stored in the DB reflect the container mount path
(`/data/...`), not the host path. When running `POST /scan`, use `{"root": "/data"}`.

```bash
# Stop and remove containers
docker compose down
```

## Bare-metal setup

Requirements: Python 3.13+, [uv](https://github.com/astral-sh/uv), Node.js 18+, pnpm

```bash
# Backend
cd tools/print-lineage
uv sync

# Frontend
cd tools/print-lineage-ui
pnpm install
```

## Bare-metal running

```bash
# Start backend (port 8000)
cd tools/print-lineage && make dev-backend

# Start frontend dev server (port 5173)
cd tools/print-lineage && make dev-frontend
```

## CLI

```bash
# Scan a directory for files and add to graph
lineage scan /path/to/3dPrintFiles

# Add a node manually
lineage add-node --type CADFile --label "lid.FCStd" --path /path/to/lid.FCStd

# Add an edge
lineage add-edge --from <node-id> --to <node-id> --type SLICED_TO

# Search
lineage search "hydro tower"

# Print lineage tree
lineage lineage <node-id>
```

## Database

SQLite at `lineage.db` (gitignored). Override with `LINEAGE_DB=/path/to/db.sqlite`.

### Backfill planned-board provenance

Before applying an existing-database backfill, stop the API and inspect the
dry-run:

```bash
lineage migrate-print-execution-model --db /path/to/lineage.db
lineage migrate-print-execution-model --db /path/to/lineage.db --yes
```

The command makes a verified sibling SQLite backup and adds only proven
`SlicedFile --EXPORTED_TO--> GCodeFile` edges. A GCodeFile is eligible only
when exactly one SlicedFile is established through the same BuildPart's
`REFERENCES` edge and `REQUIRES_BOARD → TARGETS` chain. It never uses names,
paths, or timestamps, and never rewrites canonical GCode-to-Print or
PlannedBoard-to-GCode relationships. A matching existing source is reported
as `already_linked`; a different existing source is preserved as an auditable
`conflict`, produces the unresolved exit status, and blocks any insertion. See
[`docs/workflows.md`](../../docs/workflows.md#8-backfill-planned-board-gcode-provenance)
for review, expected-count, and rollback instructions.

## Node Types

See [`docs/data-model.md`](../../docs/data-model.md) for the full node/edge
reference (types, metadata fields, cardinality, and the SQLite physical
schema). Quick color legend for the graph UI:

| Type | Color |
|------|-------|
| Project | indigo |
| BuildPart | fuchsia |
| PlannedBoard | cyan |
| SourceLink | blue |
| CADFile | green |
| SlicedFile | teal |
| PrinterProject | purple |
| GCodeFile | orange |
| DocFile | gray |
| Print | red |
| FilamentSpool | yellow |

## Testing

```bash
make test
```
