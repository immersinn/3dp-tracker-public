## MODIFIED Requirements

### Requirement: Docker Compose Local Dev Environment
The print-lineage service SHALL be runnable via `docker compose up` from the
`tools/` directory, starting both the Python API (`api` service, port 8000)
and the React/Vite UI (`ui` service, port 5173) with source directories
bind-mounted for hot-reload and HMR respectively. The host `data/` directory
SHALL be bind-mounted at `/data` inside the `api` container so that
`LINEAGE_DB` and the file scanner can access it. All runtime parameters (DB
path, CORS origins, API URL) SHALL be configurable via environment variables
documented in `tools/.env.example`.

#### Scenario: Fresh start with empty data directory
- **WHEN** a developer copies `.env.example` to `.env` and runs
  `docker compose up` for the first time
- **THEN** both containers start without error, `data/lineage.db` is created
  on the host, and the UI loads at `http://localhost:5173` with an empty
  Projects list

#### Scenario: Scanner can reach host files from container
- **WHEN** `POST /scan {"root": "/data"}` is called while the host `data/`
  directory contains `.gcode` and `.3mf` files
- **THEN** the scanner returns suggestions for those files, confirming the
  bind-mount is accessible

#### Scenario: CORS is configurable via environment variable
- **WHEN** `CORS_ORIGINS=http://localhost:5173` is set in `.env`
- **THEN** the API accepts cross-origin requests from that origin and rejects
  requests from unlisted origins

### Requirement: CORS Origins via Environment Variable
The API's CORS allowed-origins list SHALL be read from the `CORS_ORIGINS`
environment variable (comma-separated string) rather than hardcoded values.
The default value when the variable is unset SHALL be
`http://localhost:5173,http://127.0.0.1:5173`.

#### Scenario: Default CORS when env var is absent
- **WHEN** the API starts without `CORS_ORIGINS` set
- **THEN** requests from `http://localhost:5173` are accepted (default applies)

#### Scenario: Custom CORS origin accepted
- **WHEN** `CORS_ORIGINS=http://myhost:5173` is set and a request arrives
  from `http://myhost:5173`
- **THEN** the response includes the appropriate `Access-Control-Allow-Origin`
  header
