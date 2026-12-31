# Tasks: add-docker-compose-infra

## 0. Start

- [x] 0.1 Check out change and mark as in progress

## 1. API — CORS env var

- [x] 1.1 In `tools/print-lineage/src/lineage/api.py`, replace the hardcoded
      `allow_origins` list with a `CORS_ORIGINS` env var (comma-separated,
      default `http://localhost:5173,http://127.0.0.1:5173`)

## 2. Python Dockerfile

- [x] 2.1 Create `tools/print-lineage/Dockerfile`
      - Base: `python:3.13-slim`
      - Install `uv` via pip
      - Copy `pyproject.toml` + `uv.lock`, run `uv pip install --system -r
        pyproject.toml`
      - Default CMD: `uvicorn lineage.api:app --host 0.0.0.0 --port 8000
        --reload`
      - Source mounted at runtime (not baked in) so hot-reload works

## 3. Node UI Dockerfile

- [x] 3.1 Create `tools/print-lineage-ui/Dockerfile`
      - Base: `node:20-slim`
      - Install `pnpm` via corepack
      - Copy `package.json` + `pnpm-lock.yaml`, run `pnpm install`
      - Default CMD: `pnpm dev --host 0.0.0.0`
      - Source mounted at runtime so HMR works

## 4. Docker Compose

- [x] 4.1 Create `tools/docker-compose.yml` with two services:
      - `api`: build from `./print-lineage/Dockerfile`, bind-mount
        `./print-lineage/src` → `/app/src` and `../data` → `/data`, expose
        port 8000, env from `.env`
      - `ui`: build from `./print-lineage-ui/Dockerfile`, bind-mount
        `./print-lineage-ui/src` → `/app/src` and UI config files, expose
        port 5173, env from `.env`
      - Named volume NOT needed — SQLite lives in the bind-mounted `data/`
- [x] 4.2 Create `tools/.env.example` documenting:
      - `LINEAGE_DB=/data/lineage.db`
      - `CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173`
      - `VITE_API_URL=http://localhost:8000`
      - `DATA_ROOT=/data` (informational, documents the container mount path)

## 5. Makefile fixes

- [x] 5.1 Fix stale `dev-frontend` target in `tools/print-lineage/Makefile`
      (currently `cd frontend && npm run dev` → should reference
      `tools/print-lineage-ui` or note to run from that directory)
- [x] 5.2 Add `docker-up`, `docker-down`, `docker-build` targets that call
      `docker compose` from `tools/`

## 6. Smoke test

- [x] 6.1 `docker compose --project-directory tools up --build` — verify both
      containers start without errors
- [x] 6.2 `curl http://localhost:8000/projects` returns `[]` (empty DB)
- [x] 6.3 UI loads at `http://localhost:5173` and Projects page renders without
      console errors
- [x] 6.4 Create a Project via the UI — confirm it round-trips through the API
      and persists in `data/lineage.db` on the host
- [x] 6.5 Run `POST /scan` with `{"root": "/data"}` — confirm scanner can
      traverse the mounted data directory

## 7. Docs

- [x] 7.1 Add a "Docker quick-start" section to `tools/print-lineage/README.md`
      covering: copy `.env.example` → `.env`, `docker compose up`, expected
      ports, and the container path note for scanner results
- [x] 7.2 Mark task 10.3 in `add-print-lineage-tracker/tasks.md` as complete
      (this change fulfils that placeholder)
