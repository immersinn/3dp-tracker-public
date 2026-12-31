# Tasks: add-print-lineage-tracker

## 0. Start

- [x] 0.1 Check out change and mark as in progress

## 1. Project Scaffold

- [x] 1.1 Create `tools/print-lineage/` directory with `pyproject.toml` (Python 3.13+, uv, FastAPI, networkx, typer deps); `tools/print-lineage-ui/` for React frontend
- [x] 1.2 Create `src/lineage/` package skeleton (`__init__.py`, `db.py`, `graph.py`, `models.py`, `scanner.py`, `api.py`, `cli.py`)
- [x] 1.3 Create `tools/print-lineage-ui/` with Vite + React + TypeScript scaffold (pnpm, mirroring GoldenTriangle setup)
- [x] 1.4 Add `tests/` directory with pytest config + conftest.py
- [x] 1.5 Add `.gitignore` entries for `*.db`, `node_modules/`, `.env`

## 2. Data Layer

- [x] 2.1 Implement `db.py`: SQLite init, schema creation (nodes, edges, FTS5 virtual table)
- [x] 2.2 Implement `models.py`: Pydantic models for all 9 node types (including FilamentSpool) and 8 edge types (including USED_SPOOL), with type-specific `meta` schemas
- [x] 2.3 Implement node CRUD in `db.py`: `upsert_node`, `get_node`, `list_nodes`, `delete_node`
- [x] 2.4 Implement edge CRUD in `db.py`: `add_edge`, `get_edges`, `delete_edge`
- [x] 2.5 Implement FTS search in `db.py`: `search_nodes(query)` using FTS5

## 3. Graph Layer

- [x] 3.1 Implement `graph.py`: load full graph from SQLite into `networkx.DiGraph` on startup
- [x] 3.2 Implement `get_lineage(node_id, depth)`: return ancestor + descendant subgraph up to N hops
- [x] 3.3 Implement `get_ancestors(node_id)` and `get_descendants(node_id)` convenience wrappers
- [x] 3.4 Write graph sync: `add_node_to_graph`, `add_edge_to_graph` keep in-memory graph in sync with writes

## 4. File Scanner

- [x] 4.1 Implement `scanner.py`: walk directory tree, detect node type by file extension (.FCStd included; .FCBak skipped)
- [x] 4.2 Add gcode header parser: extract `nozzle_temp`, `bed_temp`, `estimated_time`, `filament_g` from gcode comments
- [x] 4.3 Add 3mf slicer metadata parser: read `Metadata/` ZIP entries to detect slicer, profile, layer height
- [x] 4.4 Implement path-hash dedup: skip files already in DB unless modified
- [x] 4.5 Return scan results as "suggestions" (not auto-committed) for user review

## 5. FastAPI Backend

- [x] 5.1 Implement `api.py` with FastAPI app and lifespan (DB init + graph load)
- [x] 5.2 Node endpoints: `GET /nodes`, `POST /nodes`, `GET /nodes/{id}`, `PATCH /nodes/{id}`, `DELETE /nodes/{id}`
- [x] 5.3 Edge endpoints: `POST /edges`, `GET /edges?from_id=&to_id=`, `DELETE /edges/{id}`
- [x] 5.4 Lineage endpoint: `GET /nodes/{id}/lineage?depth=3` — returns subgraph JSON (nodes + edges)
- [x] 5.5 Search endpoint: `GET /search?q=` — FTS over label + tags
- [x] 5.6 Scan endpoint: `POST /scan` with `{"root": "/path/to/dir"}` — returns scan suggestions
- [x] 5.7 Top-level projects summary: `GET /projects` — Project nodes
- [x] 5.8b `GET /projects/{id}` — Project detail
- [x] 5.8 Add CORS middleware for React dev server (localhost:5173)

## 6. CLI

- [x] 6.1 Implement `cli.py` with Typer: `scan <dir>`, `add-node`, `add-edge`, `search <query>`, `lineage <node-id>`
- [x] 6.2 `lineage` command: print ASCII tree of ancestors/descendants
- [x] 6.3 `search` command: tabular output (id, type, label, tags)

## 7. React Frontend

- [x] 7.1 Implement `api/client.ts`: typed fetch wrappers for all backend endpoints
- [x] 7.2 `Projects.tsx`: list top-level Projects (indigo cards) with create form
- [x] 7.2b `ProjectDetail.tsx`: show a Project's linked PrinterProjects, SourceLinks, DocFiles
- [x] 7.3 `LineageGraph.tsx`: react-flow graph, nodes colored by type, click → detail panel
- [x] 7.4 `Lineage.tsx`: page wrapping LineageGraph with depth slider and node search
- [x] 7.5 `MetaForm.tsx`: dynamic form rendered from node type (different fields per type)
- [x] 7.6 `NodeCard.tsx`: display node metadata + connected edges + quick-remove-edge button
- [x] 7.7 `Search.tsx`: full-text search → result list → navigate to file path
- [x] 7.8 `PrintLog.tsx`: chronological print history, entry form with GCodeFile + FilamentSpool linking

## 8. Node Type Legend (color scheme for UI)

- Project → indigo (top-level, visually dominant)
- SourceLink → blue
- CADFile → green
- SlicedFile → teal
- PrinterProject → purple
- GCodeFile → orange
- DocFile → gray
- Print → red
- FilamentSpool → yellow (added)

## 9. Tests

- [x] 9.1 Unit tests for `db.py`: node/edge CRUD, FTS search
- [x] 9.2 Unit tests for `graph.py`: lineage traversal, depth limits
- [x] 9.3 Unit tests for `scanner.py`: fixture files for gcode + 3mf parsing
- [x] 9.4 Integration tests for FastAPI endpoints (TestClient)

## 10. Dev Setup & Docs

- [x] 10.1 `README.md` in `tools/print-lineage/`: setup steps, how to run backend + frontend
- [x] 10.2 Add `Makefile` targets: `dev-backend`, `dev-frontend`, `scan`, `test`
- [x] 10.3 Add `docker-compose.yml` for one-command local start (delivered by `add-docker-compose-infra`)
