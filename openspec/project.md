# Project Context — 3dp-tracker

## Purpose

Tools for tracking 3D printing project lineage: from source links and CAD
files through sliced plates, gcode, and actual prints. Includes a file scanner,
graph database, REST API, and React UI.

## Phases

1. **Phase 1 — Print Lineage Tracker**: Graph-oriented lineage tracker for
   files and prints. SQLite + networkx backend, FastAPI API, React/Vite
   frontend. See `openspec/changes/add-print-lineage-tracker/`.

2. **Phase 2 — Make-Project Lifecycle** (deferred): Higher-level ideation →
   research → design → build lifecycle tracking that sits above and spawns
   lineage flows. See `openspec/changes/add-make-project-lifecycle/`.

## Domain Entities

- **SourceLink**: URL/reference where a file or design was found
- **CADFile**: Source design file (.step, .f3d, .stl, etc.)
- **SlicedFile**: Slicer output (.3mf, .chitubox, etc.)
- **PrinterProject**: Logical grouping of plates for a single build
- **GCodeFile**: Printer-ready file (one per plate)
- **DocFile**: Assembly instructions, guides, datasheets
- **Print**: Record of an actual physical print
- **Project**: Top-level organizer linking multiple PrinterProjects

## Tech Stack

- **Language**: Python 3.13+
- **Backend**: FastAPI
- **Graph/storage**: SQLite + FTS5 + networkx (MVP); Neo4j migration path
- **Frontend**: React + TypeScript + Vite, react-flow for graph viz
- **Dependency management**: uv (src layout: `package-name/src/package_name/`)
- **Formatting**: Ruff (line-length 88)
- **Testing**: pytest

## Project Conventions

- Python: Ruff formatting, 88 char line length, type hints throughout
- Kebab-case filenames, YAML frontmatter for structured notes
- **Branch strategy**: `feature/*`, `wip/*`, `claude/*`, or `copilot/*` → PR to `dev` → `main`
  - `feature/name` — scoped feature work
  - `wip/name` — exploratory / in-progress work not ready for review
  - `claude/name` — AI-assisted implementation branches
  - `copilot/*` — legacy alias, same as `claude/*`
- Commit style: imperative, 50-char summary
- Secrets in `env-configs/.env` (gitignored)

## Data Directory

`data/` is gitignored — it holds the actual print files (gcode, STLs, 3mf,
photos, etc.) which are large binaries not suited for git. Back up `data/`
separately (periodic rsync or Time Machine). The `data/3d-printer-learn/`
subdirectory is the working file library.
