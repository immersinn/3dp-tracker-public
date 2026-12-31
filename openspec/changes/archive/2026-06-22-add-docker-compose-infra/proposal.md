# Change: Add Docker Compose Infrastructure

## Why

Running the print-lineage tracker today requires two manual terminal sessions
(one for `uvicorn`, one for `vite dev`), the correct Python and Node versions
active, and the right env vars set. A Docker Compose setup replaces all of that
with a single `docker compose up`, giving a reproducible local dev environment
regardless of host toolchain.

## What Changes

- New: `tools/print-lineage/Dockerfile` — dev-mode Python image using the
  official `python:3.13-slim` base; installs deps via `uv pip install`; runs
  `uvicorn --reload` with source bind-mounted for hot-reload
- New: `tools/print-lineage-ui/Dockerfile` — dev-mode Node image using
  `node:20-slim`; installs via `pnpm`; runs `vite dev --host` with source
  bind-mounted for HMR
- New: `tools/docker-compose.yml` — two services (`api`, `ui`), shared
  bind-mount of project-root `data/` at `/data` inside both containers, env
  wiring via `tools/.env`
- New: `tools/.env.example` — documents all required env vars
- Modified: `tools/print-lineage/src/lineage/api.py` — CORS origins read from
  `CORS_ORIGINS` env var (comma-separated) instead of hardcoded `localhost:5173`
- Modified: `tools/print-lineage/Makefile` — fix stale `frontend/` path; add
  `docker-up`, `docker-down`, `docker-build` targets

## Design Decisions

### Two containers, not one
For local dev, vite's HMR is the right tool for the UI; FastAPI's
`StaticFiles` is a runtime-serving pattern for pre-built output. Keeping them
as separate services mirrors the existing two-terminal workflow and keeps each
container's responsibility clear. Collapsing to a single container (build UI →
serve via FastAPI `StaticFiles`) is a future option if a deployable artifact
is needed.

### `data/` bind-mount path convention
The host `data/` directory (project root, gitignored) is mounted at `/data`
inside both containers. The API uses `LINEAGE_DB=/data/lineage.db`. The
scanner stores paths as seen from inside the container (`/data/...`), so DB
path values differ from host paths. This is acceptable for local dev; a
`DATA_ROOT` env var is exposed for documentation even though path mapping is
not implemented in this change.

### File-manager "reveal" integration
The browser blocks `file://` links from `http://` origins (mixed-content
policy), and the API container cannot invoke `xdg-open` on the host desktop.
A "reveal in Files" feature requires a small host-side helper (e.g. a tiny
native app or browser extension) that is out of scope for this infra change.
The UI should expose a "copy path" affordance as the interim solution.

## Impact

- Affected specs: `print-lineage` (infra addition, no API/data model changes)
- Affected code: `tools/print-lineage/src/lineage/api.py` (CORS env var),
  `tools/print-lineage/Makefile` (fix + new targets)
- New files: `tools/docker-compose.yml`, `tools/.env.example`,
  `tools/print-lineage/Dockerfile`, `tools/print-lineage-ui/Dockerfile`
- No changes to existing Golden Triangle code or other specs
- Does NOT supersede `tools/print-lineage/Makefile` bare-metal workflow —
  both remain valid

## Out of Scope

- Production / deployable Docker images (multi-stage builds, nginx, image
  registry publishing)
- File-manager "reveal" / `xdg-open` integration
- Path normalization between host and container paths
- CI/CD Docker image builds
