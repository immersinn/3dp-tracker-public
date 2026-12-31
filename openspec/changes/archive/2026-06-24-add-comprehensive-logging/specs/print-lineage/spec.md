# Spec Delta: print-lineage — Add Comprehensive Logging

Change: `add-comprehensive-logging`

---

## ADDED Requirements

### Requirement: JSON Structured Backend Logging
The backend MUST emit one JSON object per log line to stdout. Each line MUST
include at minimum: `timestamp` (ISO-8601), `level` (string), `name` (logger
name), `message` (string). Additional structured fields MAY be appended per
log call. Log level MUST be configurable via the `LOG_LEVEL` environment
variable (default: `INFO`). Valid values: `DEBUG`, `INFO`, `WARNING`, `ERROR`.
No new Python packages are introduced; the JSON format is produced by a
`logging.Formatter` subclass in `api.py`.

#### Scenario: JSON line on request
- **GIVEN** the API is running with `LOG_LEVEL=INFO`
- **WHEN** a client sends `GET /nodes`
- **THEN** a single line of valid JSON is written to stdout containing
  `"method": "GET"`, `"path": "/nodes"`, `"status_code": 200`, and a positive
  `"duration_ms"` field

#### Scenario: Level filter respected
- **GIVEN** the API is running with `LOG_LEVEL=WARNING`
- **WHEN** a client sends `GET /nodes`
- **THEN** no INFO-level request log line is written for that request

---

### Requirement: HTTP Request/Response Middleware Logging
Every HTTP request MUST be logged at INFO with: `method`, `path`,
`status_code`, `duration_ms`. Logging MUST occur after the response is sent
so the status code is known.

#### Scenario: Timing captured
- **GIVEN** the API processes any request
- **WHEN** the log line is written
- **THEN** `"duration_ms"` is a positive integer

#### Scenario: 404 logged
- **GIVEN** a client requests `GET /nodes/does-not-exist`
- **WHEN** the handler raises HTTPException(404)
- **THEN** the middleware logs `method=GET`, `path=/nodes/does-not-exist`,
  `status_code=404`

---

### Requirement: Global Unhandled Exception Handler
Any Python exception not caught by a route handler MUST be caught by a global
`Exception` handler registered on the FastAPI app. The handler MUST log at
ERROR with `exc_info=True` (full traceback in the JSON line), return HTTP 500
with body `{"detail": "Internal server error"}`, and never expose raw
tracebacks or Python exception messages to the client.

#### Scenario: 500 returns generic JSON
- **GIVEN** a route raises an unexpected `RuntimeError`
- **WHEN** a client calls that route
- **THEN** the response status is 500 and the body is
  `{"detail": "Internal server error"}`
- **AND** the traceback appears in the server log at ERROR level

---

### Requirement: Scanner Exception Logging
`scanner.py` MUST NOT silently discard exceptions. Any exception during file
classification or zip-reading MUST be caught and logged at WARNING with
`exc_info=True`. Scanning MUST continue to the next file after logging the
warning.

#### Scenario: Malformed zip logged and skipped
- **GIVEN** a directory contains a file ending in `.3mf` that is not a valid zip
- **WHEN** `POST /scan` is called with that directory
- **THEN** the response includes no entry for the malformed file
- **AND** a WARNING log line appears with the file path and the exception detail
- **AND** no exception propagates to the caller

---

### Requirement: Startup and Shutdown Logging
On startup, the backend MUST log at INFO: the resolved DB path, and the count
of nodes loaded into the in-memory graph. On shutdown, the backend MUST log
at INFO a clean-shutdown message.

#### Scenario: Startup log
- **GIVEN** the API starts with `LINEAGE_DB=/data/lineage.db`
- **WHEN** the lifespan startup completes
- **THEN** INFO log lines appear: one containing the db path and one containing
  the node count

---

### Requirement: Mutation Audit Trail
Every node and edge create, update, and delete operation in `graph.py` MUST
be logged at INFO. Log lines MUST include the entity id. Create log lines MUST
also include `type` and `label`.

#### Scenario: Node create logged
- **GIVEN** `LOG_LEVEL=INFO`
- **WHEN** `POST /nodes` creates a new GCodeFile node with `id="abc-123"` and
  `label="plate1.gcode"`
- **THEN** an INFO log line appears with `"node created"`, `id="abc-123"`,
  `type="GCodeFile"`, `label="plate1.gcode"`

#### Scenario: Node delete logged
- **GIVEN** a node with `id="abc-123"` exists
- **WHEN** `DELETE /nodes/abc-123` is called
- **THEN** an INFO log line appears with `"node deleted"` and `id="abc-123"`

---

### Requirement: Frontend Error Boundary
The React app MUST be wrapped in a class-based `ErrorBoundary` component. If
a render error propagates to the boundary, it MUST display a minimal fallback
UI (not a blank screen), log the error and component stack via `console.error`,
and not crash the entire browser tab.

#### Scenario: Render error caught
- **GIVEN** the `ErrorBoundary` wraps the App
- **WHEN** a child component throws during render
- **THEN** the user sees a fallback message instead of a blank screen
- **AND** `console.error` is called with the error details

---

### Requirement: API Error Console Logging
The `req()` function in `client.ts` MUST call `console.error` with the HTTP
method, path, and status code before re-throwing on a non-OK response, so
every API failure appears in browser DevTools regardless of how the caller
handles the error.

#### Scenario: Failed request logged to console
- **GIVEN** the API returns 404 for `GET /nodes/missing`
- **WHEN** the client calls `getNode("missing")`
- **THEN** `console.error` is called with `"[API]"`, `"GET"`,
  `"/nodes/missing"`, `"→"`, `404`
- **AND** the `Error` is still thrown for the caller to handle

---

### Requirement: Auto-Dismiss Toast Notifications
The frontend MUST provide an auto-dismiss toast notification system with three
severity levels: `error` (red), `warn` (yellow), `info` (indigo). Toasts MUST
auto-dismiss after 4 seconds and render in a fixed-position bottom-right
container. No new npm dependencies may be introduced; the system is built with
Tailwind + React state. A `useToast()` hook MUST be available to any page
component via context.

#### Scenario: Error toast appears and dismisses
- **GIVEN** the `ToastProvider` wraps the app
- **WHEN** `showToast("Failed to save", "error")` is called
- **THEN** a red toast with "Failed to save" appears in the bottom-right corner
- **AND** after 4 seconds the toast disappears automatically

---

### Requirement: API Errors Surface to User via Toast
All previously-silent catch blocks in page components MUST be replaced with
calls to `showToast(message, 'error')`. Pages in scope: `Projects.tsx`,
`ProjectDetail.tsx`, `Search.tsx`, `PrintLog.tsx`.

#### Scenario: Project status fetch failure visible
- **GIVEN** the API is unreachable
- **WHEN** the Projects page loads and the status-options fetch fails
- **THEN** a red toast appears: "Failed to load project statuses"
- **AND** the page renders its other content (graceful degradation)

#### Scenario: Search failure visible
- **GIVEN** the API returns 500 on `GET /search`
- **WHEN** the user submits a search query
- **THEN** a red toast appears indicating the search failed
- **AND** the result list is empty (not stale from a previous query)

---

### Requirement: Dev-Mode Verbose Logging
The frontend MUST support a `VITE_LOG_LEVEL` environment variable. When set
to `debug`, `log.debug(...)` calls emit to `console.debug`. When unset or set
to any other value, `log.debug(...)` is a no-op. `log.error(...)` MUST always
emit to `console.error` regardless of `VITE_LOG_LEVEL`.

#### Scenario: Debug suppressed by default
- **GIVEN** `VITE_LOG_LEVEL` is not set
- **WHEN** `log.debug("loaded 42 nodes")` is called at runtime
- **THEN** nothing appears in the browser console

#### Scenario: Debug visible in dev mode
- **GIVEN** `VITE_LOG_LEVEL=debug`
- **WHEN** `log.debug("loaded 42 nodes")` is called
- **THEN** `"loaded 42 nodes"` appears in the browser console as a debug message
