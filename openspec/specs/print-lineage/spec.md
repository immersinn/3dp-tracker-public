# print-lineage Specification

## Purpose
TBD - created by archiving change add-print-lineage-tracker. Update Purpose after archive.
## Requirements
### Requirement: Project Node — Top-Level Organizer
The system SHALL support a `Project` node type as a human-meaningful organizing
unit (e.g. "Living Room Organizer", "RC Car Body Kit") that sits above the
lineage DAG. A Project SHALL link to one or more `PrinterProject` nodes via
`INCLUDES` edges, to `SourceLink` nodes via `REFERENCES` edges (with an
optional `role` property: inspiration/base/remix), and to `DocFile` nodes via
`DOCUMENTED_BY` edges. Project metadata SHALL include: name, description,
status (planned/in_progress/blocked/paused/complete), tags, thumbnail_path,
and notes. Lineage traversal (ancestor/descendant) SHALL NOT follow `INCLUDES`,
`REFERENCES`, or `DOCUMENTED_BY` edges — these are organizational, not
derivation.

The Projects UI SHALL color each project card by status:
`planned`→gray, `in_progress`→indigo, `blocked`→red, `paused`→yellow,
`complete`→green.

The Project Detail view SHALL allow inline editing of the project name (label)
and SHALL provide a delete action with an inline confirmation prompt. Deleting
a project SHALL call `DELETE /nodes/{id}` and redirect to the projects list.

The Project Detail view SHALL embed a lineage graph rooted at the project node
with depth 5, giving users a visual overview of the full print lineage spawned
by the project.

The Project creation form and Project edit form SHALL use a tag pill input
with autocomplete. Autocomplete suggestions SHALL be sourced from
`GET /meta/tags` and filtered to match the user's current input prefix
(case-insensitive). Committed tags SHALL be rendered as colored pills:
purple when the tag already exists in the system, green when it is new.

#### Scenario: Project card color reflects status
- **WHEN** a Project node has `meta.status = "blocked"`
- **THEN** its card on the Projects list page has a red background and border

#### Scenario: Project card uses default color when status absent
- **WHEN** a Project node has no `status` in `meta`
- **THEN** its card uses the default indigo style

#### Scenario: Project name can be edited from the detail view
- **WHEN** the user opens the Edit form on a Project detail page and changes
  the name to "Tower v2"
- **THEN** `PATCH /nodes/{id}` is called with `{ "label": "Tower v2" }` and
  the page header updates to "Tower v2"

#### Scenario: Project delete with confirm
- **WHEN** the user clicks "Delete project" and confirms the inline prompt
- **THEN** `DELETE /nodes/{id}` is called and the user is redirected to
  `/projects`

#### Scenario: Project delete cancel
- **WHEN** the user clicks "Delete project" but then clicks "Cancel"
- **THEN** no DELETE request is made and the page remains unchanged

#### Scenario: Project detail shows lineage graph
- **WHEN** a Project detail page loads
- **THEN** a lineage graph section appears at the bottom of the page, showing
  any nodes connected to the project via derivation edges (SPAWNED,
  DERIVED_FROM, SLICED_TO, etc.) up to depth 5; the section is hidden if no
  such connections exist (i.e., only the project root would be displayed)
- NOTE: INCLUDES/REFERENCES/DOCUMENTED_BY are organizational edges, not
  derivation edges; PrinterProjects linked via INCLUDES will NOT appear in
  this view

#### Scenario: Autocomplete suggests existing tags on prefix match
- **WHEN** the user types "fd" in the tag input on the create form and "fdm"
  exists in `GET /meta/tags`
- **THEN** a dropdown shows "fdm" as a suggestion

#### Scenario: New tag renders as green pill
- **WHEN** the user commits a tag "mynewtag" that does not appear in
  `GET /meta/tags`
- **THEN** the pill renders with green styling

#### Scenario: Existing tag renders as purple pill
- **WHEN** the user commits a tag "fdm" that already appears in
  `GET /meta/tags`
- **THEN** the pill renders with purple styling

#### Scenario: Tag committed on Space key
- **WHEN** the user types "petg" and presses Space
- **THEN** "petg" is committed as a pill and the text input clears

#### Scenario: Tag committed by alternate actions
- **WHEN** the user has pending non-empty tag text
- **THEN** pressing Enter, pressing Tab, or leaving the input commits the tag

#### Scenario: Existing suggestion selected
- **WHEN** the user clicks a case-insensitive prefix match for an existing tag
- **THEN** the canonical existing spelling is committed and the input clears

#### Scenario: Existing suggestion selected by keyboard
- **WHEN** the user navigates matching suggestions with Arrow keys and presses
  Enter
- **THEN** the active suggestion's canonical spelling is committed

#### Scenario: Duplicate tag is ignored
- **WHEN** a committed tag already matches pending text case-insensitively
- **THEN** committing the pending text does not add another pill

#### Scenario: Tag removed via pill dismiss button
- **WHEN** the user clicks the × on a committed tag pill
- **THEN** that tag is removed from the list

#### Scenario: Tags saved on project creation
- **WHEN** the user commits existing and new tags and submits the Project form
- **THEN** `POST /nodes` receives the exact committed `tags` array

#### Scenario: Existing tags loaded for project edit
- **WHEN** the user opens Edit for a Project that already has tags
- **THEN** those tags are initialized as removable pills

#### Scenario: Tags saved on project update
- **WHEN** the user edits tags on the Project detail page and saves
- **THEN** `PATCH /nodes/{id}` is called with the updated `tags` array

#### Scenario: Updated tags persist
- **WHEN** a Project's tags are updated and the Project is loaded again
- **THEN** the updated tags are displayed and `GET /meta/tags` reflects the
  current tag catalog

### Requirement: Graph Data Model
The system SHALL represent print artifacts as a directed graph where nodes are
typed artifacts (Project, BuildPart, PlannedBoard, SourceLink, CADFile,
SlicedFile, PrinterProject, GCodeFile, DocFile, Print, FilamentSpool) and
edges are typed derivation/membership/organizational relationships (INCLUDES,
REALIZED_BY, REQUIRES_BOARD, TARGETS, REFERENCES, SPAWNED, DERIVED_FROM,
SLICED_TO, PART_OF, EXPORTED_TO, DOCUMENTED_BY, PRINTED_AS, SATISFIES_PLAN,
USED_SPOOL). Each node type SHALL carry a type-specific metadata schema stored
as a JSON blob alongside common fields (id, label, tags, path, timestamps). A
SlicedFile MAY have multiple `SLICED_TO` edges from different CADFile nodes
(mixed-source plates).

For print execution, SlicedFile is the slicer master:
`SlicedFile --EXPORTED_TO--> GCodeFile --PRINTED_AS--> Print`.
`PlannedBoard --TARGETS--> GCodeFile` identifies the exact printer-ready
output required by a plan. Existing direct-print and board-target edges are
canonical and SHALL not be retargeted, reversed, or deleted by provenance
backfill. `BuildPart --REFERENCES--> SlicedFile` does not affect burndown and
is authoritative only as structural evidence for the planned-board GCode
provenance backfill. Each GCodeFile SHALL have at most one SlicedFile
`EXPORTED_TO` source. For a Print linked to a PlannedBoard by
`SATISFIES_PLAN`, a `success` result SHALL have exactly one
`GCodeFile --PRINTED_AS--> Print` edge from that board's `TARGETS` GCodeFile.
A `fail` or `partial` result SHALL remain an actual-attempt record and MAY
retain or change a different execution GCodeFile without completing the
board. A transition of such a linked Print to `success` SHALL enforce the
same target match.

Editing an existing Print's execution GCodeFile and final `result` SHALL use
one atomic server operation that accepts the proposed final pair. The server
SHALL validate that pair before modifying the Print metadata or its
`PRINTED_AS` edge. For a valid update, the final metadata and the replacement
execution edge, if it changed, SHALL commit in the same transaction. When the
validation rejects the pair or the transaction fails, the operation SHALL
leave the Print's pre-request metadata and `PRINTED_AS` edge unchanged. The
client SHALL use this operation rather than independently patching metadata
and rewriting the execution edge.

#### Scenario: Node with full metadata
- **WHEN** a GCodeFile node is created with path, printer, estimated_time_s,
  filament_g, nozzle_temp_c, bed_temp_c
- **THEN** all fields are persisted and retrievable by node id

#### Scenario: CAD derivation remains available
- **WHEN** a SLICED_TO edge is created from a CADFile node to a SlicedFile node
- **THEN** querying the CADFile's descendants returns the SlicedFile

#### Scenario: Edge records derivation
- **WHEN** a SLICED_TO edge is created from a CADFile node to a SlicedFile node
- **THEN** querying the CADFile's descendants returns the SlicedFile

#### Scenario: Canonical execution topology
- **WHEN** a SlicedFile master exports GCode and that output is printed
- **THEN** graph traversal follows
  `SlicedFile --EXPORTED_TO--> GCodeFile --PRINTED_AS--> Print`

#### Scenario: Canonical board target is retained
- **WHEN** a PlannedBoard targets a GCodeFile that has a proven SlicedFile
  master
- **THEN** the board continues to target that GCodeFile after provenance
  backfill

#### Scenario: Failed attempt retains its actual execution GCode
- **WHEN** a failed or partial Print linked to a PlannedBoard has an actual
  GCodeFile different from that board's target
- **THEN** the actual execution relationship remains editable and the board
  remains pending

#### Scenario: Successful planned print must match its board target
- **WHEN** a Print linked to a PlannedBoard is created or changed to
  `result = success`
- **THEN** its execution GCodeFile is the board's `TARGETS` GCodeFile or the
  write is rejected

#### Scenario: Atomic successful execution update
- **WHEN** a board-linked failed Print is changed to `result = success` with
  that board's target GCodeFile
- **THEN** the server commits the final Print metadata and `PRINTED_AS`
  relationship together in one operation

#### Scenario: Rejected execution update preserves existing state
- **GIVEN** a board-linked partial Print has metadata and a `PRINTED_AS` edge
  from a non-target actual GCodeFile
- **WHEN** an execution update requests `result = success` with that
  non-target GCodeFile
- **THEN** validation rejects the operation and the Print's metadata and
  `PRINTED_AS` edge remain exactly as they were before the request

### Requirement: SQLite Persistence
The system SHALL persist all nodes and edges in a local SQLite database with an
FTS5 virtual table over node labels and tags. The schema SHALL use a JSON blob
for type-specific metadata so new fields can be added without migrations.

#### Scenario: Deduplication by path hash
- **WHEN** a scanner attempts to add a file already present (same sha256 path
  hash)
- **THEN** the existing node is updated rather than duplicated

#### Scenario: Full-text search
- **WHEN** a user searches for "benchy"
- **THEN** all nodes whose label or tags contain "benchy" are returned

### Requirement: In-Memory Graph Traversal
The system SHALL load the full node/edge graph into a networkx DiGraph on
startup and keep it in sync with writes. Lineage queries SHALL use networkx
traversal with a configurable depth limit.

#### Scenario: Ancestor traversal
- **WHEN** lineage is queried for a Print node with depth=10
- **THEN** the response subgraph includes the originating GCodeFile,
  SlicedFile, CADFile, and SourceLink

#### Scenario: Depth limit respected
- **WHEN** lineage is queried with depth=1
- **THEN** only directly connected nodes (±1 hop) are returned

### Requirement: File System Scanner
The system SHALL scan a directory tree and classify files by extension into
node types. The scanner SHALL parse gcode headers for print settings and 3mf
ZIP metadata for slicer settings. Scanner results SHALL be returned as
suggestions requiring user confirmation before being committed to the graph.

#### Scenario: Gcode header extraction
- **WHEN** a .gcode file with `; nozzle_temperature: 215` in its header is scanned
- **THEN** the suggested GCodeFile node has nozzle_temp_c=215

#### Scenario: Unknown extension skipped
- **WHEN** a .zip file is encountered during scan
- **THEN** it is not included in scan suggestions

### Requirement: FastAPI Backend
The system SHALL expose a FastAPI HTTP API for node/edge CRUD, lineage
traversal, full-text search, file scan, and project summary. The API SHALL
return typed JSON responses matching Pydantic models.

#### Scenario: Lineage endpoint returns subgraph
- **WHEN** GET /nodes/{id}/lineage?depth=3 is called
- **THEN** the response contains a `nodes` array and an `edges` array
  representing the subgraph within 3 hops

#### Scenario: Scan endpoint accepts directory path
- **WHEN** POST /scan is called with {"root": "/home/user/prints"}
- **THEN** the response contains a list of suggested nodes with detected type
  and extracted metadata

### Requirement: React Frontend
The system SHALL provide a React/TypeScript single-page application for
creating and viewing PrinterProjects, navigating lineage graphs, searching
files, and logging actual prints. The lineage graph SHALL be rendered with
react-flow, with nodes colored by type.

#### Scenario: Project creation
- **WHEN** a user fills the new-project form and submits
- **THEN** a PrinterProject node is created and appears in the projects list

#### Scenario: Lineage navigation
- **WHEN** a user clicks a node in the lineage graph
- **THEN** a detail panel shows that node's metadata and connected edges

#### Scenario: File search and navigation
- **WHEN** a user searches for a term and selects a result
- **THEN** the file's path is displayed and copyable for navigation

### Requirement: FilamentSpool Node and Spool Tracking
The system SHALL support a `FilamentSpool` node type for tracking physical
filament spools. A FilamentSpool node SHALL carry: brand, material (PLA/PETG/
ASA/TPU/etc.), color, color_hex (optional), diameter_mm, kg_total, kg_remaining,
purchase_date, and notes. A `GCodeFile` node SHALL carry a `filament_spec` field
(intended material + color, parseable from gcode filename conventions). A Print
SHALL link to the actual spool used via a `USED_SPOOL` edge, enabling per-spool
consumption tracking and cost-per-print analysis.

#### Scenario: Spool consumption tracking
- **WHEN** a Print node with USED_SPOOL edge to a FilamentSpool is created
- **THEN** querying the FilamentSpool's incoming USED_SPOOL edges returns all
  prints that consumed that spool

#### Scenario: GCodeFile carries intended filament spec
- **WHEN** a GCodeFile is created with filament_material="PETG" and
  filament_color="gray"
- **THEN** the node's meta fields reflect the intended filament spec,
  distinct from the actual spool used at print time

### Requirement: CLI Interface
The system SHALL provide a Typer CLI for scanning directories, adding
nodes/edges, searching, and printing lineage trees without the frontend.

#### Scenario: CLI scan
- **WHEN** `lineage scan /path/to/prints` is run
- **THEN** scan suggestions are printed in tabular form and the user is
  prompted to confirm each batch

#### Scenario: CLI lineage tree
- **WHEN** `lineage lineage <node-id>` is run
- **THEN** an ASCII tree of ancestors and descendants is printed to stdout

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

### Requirement: Print Time Entry and Display in Hours and Minutes
The Print Log form SHALL accept actual print time and planned print time as
separate hours and minutes inputs rather than raw seconds. The system SHALL
store both values internally as integer seconds (`actual_time_s`,
`planned_time_s`). The print list display SHALL render durations as "Xh Ym",
omitting the hours component when zero and omitting the minutes component when
zero. When both actual and planned times are present on a record, both SHALL
be displayed together.

At least one of `actual_time_s` or `planned_time_s` SHALL be non-zero before
the form allows submission. See Requirement: Print Time Required on Submit.

#### Scenario: Time stored as seconds, displayed as h/m
- **WHEN** a print is logged with actual time 1h 20m (4800s)
- **THEN** `GET /nodes/{id}` returns `meta.actual_time_s = 4800` and the UI
  displays "1h 20m"

#### Scenario: Minutes-only time omits hour component
- **WHEN** a print is logged with actual time 0h 45m (2700s)
- **THEN** the UI displays "45m" (not "0h 45m")

#### Scenario: Both times shown together
- **WHEN** a print has `actual_time_s = 4800` and `planned_time_s = 5400`
- **THEN** the UI displays "1h 20m / est. 1h 30m"

#### Scenario: Planned-only time is displayed
- **WHEN** a print has no `actual_time_s` and `planned_time_s = 7200`
- **THEN** the UI displays "est. 2h"

### Requirement: Optional Planned Time on Print Records
The `PrintMeta` schema SHALL include an optional `planned_time_s` field
(`int | None`, default `null`) representing the expected print duration in
seconds. Existing Print records without this field SHALL continue to function
without migration. The Print Log form SHALL expose paired h/m inputs for
planned time, submitting `planned_time_s` only when at least one of the inputs
is non-zero.

#### Scenario: Planned time persists and round-trips
- **WHEN** a Print node is created with `meta.planned_time_s = 3600`
- **THEN** `GET /nodes/{id}` returns `meta.planned_time_s = 3600`

#### Scenario: Existing records unaffected
- **WHEN** a Print node exists without a `planned_time_s` field
- **THEN** `GET /nodes/{id}` returns `meta.planned_time_s = null` with no
  error

### Requirement: GCode File Browser Shortcut in Print Log Form
The Print Log form SHALL provide a "Browse…" file picker
(`<input type="file" accept=".gcode,.3mf">`) alongside the GCode file
dropdown. When a file is selected via the picker the system SHALL:
(a) search existing GCodeFile nodes for a case-insensitive label match on the
filename; (b) if matched, auto-select that node and display a confirmation;
(c) if not matched, display an inline prompt offering to register the file
as a new GCodeFile node with `path = null`. The dropdown SHALL remain
functional and take precedence when changed manually after a browse action.

#### Scenario: Browser auto-matches existing GCodeFile node
- **WHEN** the user browses to "lid_v2.gcode" and a GCodeFile node labelled
  "lid_v2.gcode" already exists
- **THEN** that node is auto-selected in the dropdown and a "✓ lid_v2.gcode
  matched" message is shown

#### Scenario: Unmatched file offers registration
- **WHEN** the user browses to "base_plate.gcode" and no GCodeFile node with
  that label exists
- **THEN** an inline prompt appears asking to register the file; on
  confirmation a new GCodeFile node is created with `label = "base_plate.gcode"`
  and `path = null`, and it is auto-selected in the dropdown

#### Scenario: Manual dropdown change clears browse state
- **WHEN** the user browses to a file (matched or unmatched) and then changes
  the dropdown selection manually
- **THEN** the match/prompt message is cleared

### Requirement: LLM Agent Chat Endpoint

The system SHALL expose a `POST /agent/chat` endpoint that accepts a
natural-language message and optional conversation history, invokes a
LangGraph ReAct agent grounded in the lineage DB, and returns a plain-text
reply with a list of source nodes referenced during reasoning plus additive
typed semantic evidence.

The endpoint SHALL return HTTP 503 with `{"detail": "Agent not configured"}`
when `AGENT_PROVIDER` is not set or agent initialization failed at startup.
It SHALL NOT return 500 for missing configuration — this is an expected
operational state (e.g. CI, dev without LLM keys).

Request schema:
```json
{
  "message": "What projects are complete?",
  "history": [
    {"role": "user",      "content": "..."},
    {"role": "assistant", "content": "..."}
  ]
}
```

Response schema:
```json
{
  "reply": "You have 3 complete projects: ...",
  "sources": [
    {"id": "uuid", "type": "Project", "label": "Living Room Organizer"}
  ],
  "evidence": [
    {
      "kind": "relationship_path",
      "label": "Sliced file exported to G-code",
      "ontology_iri": "https://schemas.3dp-tracker.dev/ontology/printing-process#exportedTo"
    }
  ]
}
```

#### Scenario: Question about project status (canonical fixture)

- **GIVEN** the DB contains "Hydro Tower" (complete), "RC Car Body Kit" (complete),
  "Cable Organizer" (in_progress), "Raspberry Pi Case" (planned)
- **WHEN** a client sends `POST /agent/chat` with `{"message": "What projects are complete?", "history": []}`
- **THEN** the `reply` names "Hydro Tower" and "RC Car Body Kit"; it does NOT
  mention Cable Organizer or Raspberry Pi Case; `sources` contains both Project nodes

#### Scenario: Stateless — history is client responsibility

- **GIVEN** a multi-turn conversation
- **WHEN** the client sends message N with `history` containing messages 1…N-1
- **THEN** the agent uses the full history for context, and the server retains
  no session state between requests

#### Scenario: 503 when not configured

- **GIVEN** `AGENT_PROVIDER` is not set in the environment
- **WHEN** a client sends `POST /agent/chat`
- **THEN** the response status is 503 and the body is
  `{"detail": "Agent not configured"}`

#### Scenario: App starts without LLM keys

- **GIVEN** `AGENT_PROVIDER` is not set
- **WHEN** the API starts up
- **THEN** all other endpoints (`/nodes`, `/search`, `/projects`, etc.) respond
  normally; no startup error is raised

### Requirement: Agent Tool Set — Lineage DB Query Tools

The LangGraph ReAct agent SHALL have access to the following read-only tools.
All tools MUST be read-only; no tool may mutate nodes, edges, or any DB state.

**`list_projects_by_status(status)`** — returns all Project nodes whose
`meta.status` matches the given value (case-insensitive). Valid values mirror
`ProjectStatus` enum: `planned`, `in_progress`, `blocked`, `paused`, `complete`.

**`search_lineage(query)`** — full-text search over node labels and tags via
the existing FTS5 index. Returns up to 50 matching nodes of any type.

**`list_nodes_by_type(node_type)`** — returns all nodes of the given type.
Valid values mirror `NodeType` enum values.

**`get_node_lineage(node_id, depth)`** — returns the ancestor and descendant
subgraph for a node up to `depth` hops (default 3, max 10). Only lineage
edges are followed (SPAWNED, DERIVED_FROM, SLICED_TO, PART_OF, EXPORTED_TO,
PRINTED_AS, USED_SPOOL).

**`find_prints_by_filament(brand, material, color)`** — returns Print nodes
that used FilamentSpool nodes matching the given criteria (partial/empty
values act as wildcards). Traverses `USED_SPOOL` edges from matching spools
back to Print nodes. *Requires `update-filament-spool-tracking` to be merged.*

#### Scenario: Status query uses correct tool (canonical fixture)
- **GIVEN** "Cable Organizer" has `meta.status = "in_progress"`
- **WHEN** the agent receives "Which projects are in progress?"
- **THEN** it invokes `list_projects_by_status("in_progress")`, the reply names
  "Cable Organizer", and `sources` contains that Project node

#### Scenario: Status argument is case-insensitive
- **WHEN** the agent calls `list_projects_by_status("Complete")` (uppercase)
- **THEN** the result is identical to calling it with `"complete"`

#### Scenario: FTS search (canonical fixture)
- **GIVEN** nodes labelled "benchy.gcode" and "Benchy calibration" exist
- **WHEN** the agent receives "Find anything related to benchy"
- **THEN** it invokes `search_lineage("benchy")` and the reply references both nodes

#### Scenario: Lineage traversal (canonical fixture)
- **GIVEN** the Hydro Tower lineage chain exists (Project → PrinterProject →
  GCodeFile → Print → FilamentSpool)
- **WHEN** the agent receives "What's the full lineage of the Hydro Tower project?"
- **THEN** it calls `search_lineage("Hydro Tower")` to get the id, then
  `get_node_lineage(id, depth=5)`, and the reply describes the chain from
  Project through to the FilamentSpool

#### Scenario: Multi-turn follow-up uses history
- **GIVEN** turn 1: "What's in progress?" → reply: "Cable Organizer"
- **WHEN** turn 2: "Tell me more about it" is sent with history containing turn 1
- **THEN** the agent identifies "it" as Cable Organizer from history context
  (without needing the user to repeat the name) and calls tools to retrieve detail

#### Scenario: Out-of-scope query is declined gracefully
- **WHEN** the agent receives "What's the weather in San Francisco?"
- **THEN** it calls no tools, replies that it can only help with lineage data,
  and returns `sources = []`

#### Scenario: Empty DB — no matching nodes
- **GIVEN** no Project nodes exist with `meta.status = "complete"`
- **WHEN** the agent receives "What projects are complete?"
- **THEN** the reply states that no complete projects were found; it does NOT
  invent project names

#### Scenario: All tools are read-only
- **WHEN** any agent tool is invoked
- **THEN** no node, edge, or DB record is created, updated, or deleted

---

### Requirement: System Prompt and Behavioral Constraints

The agent MUST be initialized with a system prompt that includes all of the
following:

1. **Role**: read-only assistant for a 3D printing lineage tracker; must not
   invent data; must decline out-of-scope questions gracefully.
2. **Date context**: today's date in `YYYY-MM-DD` format, injected at agent
   creation time. Required for queries using relative time ("recent", "last week").
3. **Semantic schema description**: generated from the validated VKG,
   including supported node metadata, ontology concepts, relationship
   directions, classifications, and future/unsupported limits.
4. **Tool guidance**: for each tool, when to use it and what it returns.
5. **Response format**: use node labels (not IDs) in prose; state explicitly
   when no results are found; distinguish ontology concepts from database
   facts; cap list replies at bullets for 3+ items.

The system prompt MUST be constructed once in `create_agent()` and applied
uniformly to all requests.

#### Scenario: Out-of-scope query declined without tool calls

- **WHEN** the agent receives a question unrelated to 3D printing or the
  lineage database (e.g. "What's the weather?", "Write me a poem")
- **THEN** the agent calls no tools, returns a polite decline explaining it
  can only help with lineage data, and `sources = []`

#### Scenario: No-data answer states absence explicitly

- **WHEN** a tool returns zero results for a valid query
- **THEN** the reply states that no matching data was found; it does NOT
  invent entity names or fabricate plausible-sounding results

#### Scenario: Date-relative query uses injected date

- **GIVEN** today is 2026-06-22 and two prints exist: one dated 2026-06-15
  and one dated 2026-05-01
- **WHEN** the agent receives "What did I print this month?"
- **THEN** the reply references the 2026-06-15 print and not the May print

### Requirement: Tool Return Format Contract

All agent tool functions MUST return `list[dict]`. Each dict MUST contain at
minimum `{"id": str, "type": str, "label": str}`. Tools MAY include additional
keys (e.g. `meta`) to give the LLM richer context.

Tools that encounter an invalid argument (e.g. unknown `node_type`) MUST return
`[{"error": "<description>"}]` rather than raising an exception into the agent.

Tools MUST have non-empty `@tool` docstrings that describe when to use the tool,
what arguments mean, and what the tool returns. These docstrings are the primary
signal the LLM uses to select between tools.

#### Scenario: Invalid node type returns error dict, not exception
- **WHEN** the agent calls `list_nodes_by_type("Bogus")`
- **THEN** the tool returns `[{"error": "Unknown node type: Bogus"}]` and the
  agent incorporates this into its reply rather than crashing

#### Scenario: `get_node_lineage` returns flat node list, not SubGraph
- **WHEN** `get_node_lineage` is called for any valid node
- **THEN** the tool returns a list of dicts (one per node in the subgraph);
  edge objects are NOT included in the return value

---

### Requirement: Provider-Agnostic LLM Configuration

The agent SHALL support multiple LLM providers selectable via environment
variable, with no provider hard-coded. Supported providers for first pass:
`openai`, `anthropic`. The API SHALL start normally if no provider is
configured; only the `/agent/chat` endpoint is affected.

| Env var          | Purpose                                  | Default   |
|------------------|------------------------------------------|-----------|
| `AGENT_PROVIDER` | LLM provider name (`openai`/`anthropic`) | _(unset)_ |
| `AGENT_MODEL`    | Model identifier for the chosen provider | `gpt-4o`  |
| `OPENAI_API_KEY` | Required when `AGENT_PROVIDER=openai`    | _(unset)_ |
| `ANTHROPIC_API_KEY` | Required when `AGENT_PROVIDER=anthropic` | _(unset)_ |

#### Scenario: OpenAI provider
- **GIVEN** `AGENT_PROVIDER=openai`, `AGENT_MODEL=gpt-4o`, and a valid
  `OPENAI_API_KEY`
- **WHEN** the API starts
- **THEN** `/agent/chat` is operational using GPT-4o

#### Scenario: Anthropic provider
- **GIVEN** `AGENT_PROVIDER=anthropic`, `AGENT_MODEL=claude-sonnet-4-6`, and
  a valid `ANTHROPIC_API_KEY`
- **WHEN** the API starts
- **THEN** `/agent/chat` is operational using Claude Sonnet

#### Scenario: Unknown provider logged, endpoint disabled
- **GIVEN** `AGENT_PROVIDER=ollama` (unsupported)
- **WHEN** the API starts
- **THEN** a WARNING is logged, `_agent` remains `None`, and `/agent/chat`
  returns 503

---

### Requirement: Ask AI Tab on Search Page

The Search page SHALL expose a tab toggle between "Keyword" (existing FTS
search) and "Ask AI" (agent chat). The existing keyword search behaviour SHALL
be fully preserved under its tab.

The Ask AI tab SHALL display:
- A text input and submit button for the current message
- A scrollable message history (user and assistant turns)
- A "Sources" list below the chat showing node type, label, and a link to
  the lineage view (`/lineage/:id`) for each referenced node

The frontend SHALL maintain conversation history in component state
(stateless on the server). History is cleared on page reload.

#### Scenario: Keyword tab preserved
- **WHEN** a user navigates to `/search` and selects the "Keyword" tab
- **THEN** the FTS search form and results table behave identically to before
  this change

#### Scenario: Ask AI tab sends history
- **GIVEN** a two-turn conversation ("What projects are complete?" → reply;
  "Which one is most recent?" → ?)
- **WHEN** the user submits the second message
- **THEN** the request body includes both prior turns in `history` so the
  agent can use them as context

#### Scenario: Sources embedded per agent reply (not global)
- **GIVEN** a two-turn conversation where turn 1 returns 2 source nodes and
  turn 2 returns 3 different source nodes
- **WHEN** both replies are displayed in the chat history
- **THEN** each AI bubble shows only its own sources; turn 1 sources remain
  visible below turn 1's bubble (they are not overwritten by turn 2)

#### Scenario: Sources link to lineage
- **GIVEN** the agent reply references a Project node with id `abc`
- **WHEN** the user clicks the source in the Sources list
- **THEN** they are navigated to `/lineage/abc`

#### Scenario: Loading state shown during agent call
- **WHEN** the user submits a question and the agent is processing
- **THEN** the submit button is disabled and a "Thinking…" placeholder is
  visible; no partial results are shown until the reply arrives

#### Scenario: Not-configured state shown in UI
- **GIVEN** the API returns 503 for `/agent/chat`
- **WHEN** the user submits a question on the Ask AI tab
- **THEN** a yellow error message "Agent not available — check server
  configuration" is shown above the input; prior messages are retained

#### Scenario: LLM failure surfaced to user
- **GIVEN** the API returns 502 for `/agent/chat`
- **WHEN** the user submits a question on the Ask AI tab
- **THEN** a yellow error message "Agent request failed — try again shortly"
  is shown; prior messages are retained

### Requirement: Collapsible Source List per Agent Reply

The Sources list displayed below each agent reply in the AI chat panel SHALL
be collapsible. When an agent reply includes one or more source nodes, the
list SHALL be collapsed by default and a toggle button labeled
"Show N sources" (where N is the source count) SHALL be visible.

Clicking the toggle SHALL expand the list and change the button label to
"Hide sources". Clicking again SHALL collapse it. Each individual reply's
expand/collapse state is independent of other replies.

When a reply has zero sources, no toggle button and no list are rendered
(unchanged from current behaviour).

The expanded source list SHALL render identically to the current pill layout
(node type badge + label, linking to `/lineage/:id`).

The collapsed/expanded state is ephemeral: it is NOT persisted across page
reloads or navigation events.

#### Scenario: Sources start collapsed
- **GIVEN** the agent returns a reply with 3 source nodes
- **WHEN** the agent bubble is first rendered
- **THEN** the source pills are NOT visible and a "Show 3 sources" button is shown

#### Scenario: Toggle expands sources
- **GIVEN** a reply with sources is rendered in collapsed state
- **WHEN** the user clicks the "Show N sources" button
- **THEN** the source pills become visible and the button label changes to
  "Hide sources"

#### Scenario: Toggle collapses sources
- **GIVEN** a reply with sources is rendered in expanded state
- **WHEN** the user clicks the "Hide sources" button
- **THEN** the source pills are hidden and the button label reverts to
  "Show N sources"

#### Scenario: Replies are independent
- **GIVEN** a two-turn conversation where both turns have sources
- **WHEN** the user expands the sources on the first reply
- **THEN** the second reply's sources remain collapsed

#### Scenario: No toggle for empty sources
- **GIVEN** the agent returns a reply with zero source nodes
- **WHEN** the agent bubble is rendered
- **THEN** no toggle button and no source list are shown

### Requirement: Lineage Graph Topology-Aware Layout
The lineage graph SHALL use a topology-aware directed layout algorithm (dagre,
TB direction) to position nodes. Node positions SHALL reflect graph depth so
that derivation ancestors appear above their descendants. All edges SHALL
render with a closed arrowhead at the target end. Edge anchors SHALL attach to
the bottom of source nodes and the top of target nodes, matching the top-to-bottom
flow direction.

#### Scenario: Parent renders above child
- **WHEN** a lineage subgraph contains a `CADFile → GCodeFile → Print` chain
- **THEN** `CADFile` is positioned above `GCodeFile`, which is above `Print`,
  with edges pointing downward through the chain

#### Scenario: Edge anchors correct for TB layout
- **WHEN** the lineage graph renders a directed edge from node A to node B
- **THEN** the edge leaves from the bottom handle of node A and arrives at the
  top handle of node B, regardless of array order in the API response

#### Scenario: Closed arrowhead on all edges
- **WHEN** any lineage edge is rendered
- **THEN** a closed arrowhead is visible at the target end of the edge,
  indicating the direction of derivation

#### Scenario: fitView still active after layout
- **WHEN** the lineage graph finishes laying out nodes
- **THEN** the viewport auto-fits to show all nodes without requiring manual
  zoom or pan

### Requirement: Print Log Record Editing
The Print Log page SHALL provide an Edit button on each print card. Clicking
Edit SHALL open the existing log form pre-filled with that record's current
values (label, date, printer, actual time, planned time, result, notes) and
its current project/gcode file/spool associations. Submitting the edit form
SHALL call `PATCH /nodes/{id}` with a fully merged `PrintMeta` payload
(the record's existing meta merged with the edited fields, so meta fields
not shown in the form are preserved rather than reset) and, on success,
refresh the print list and close the form. A Cancel action SHALL close the
form without making any API call.

The edit form SHALL also allow changing the print's linked project, gcode
file, and filament spool(s). On save, the system SHALL diff the selected
associations against the record's existing edges: edges no longer selected
SHALL be deleted, and edges for newly selected associations SHALL be
created. No new backend endpoint is required — this uses the existing
`POST /edges` and `DELETE /edges/{id}`.

#### Scenario: Edit pre-fills current values
- **WHEN** the user clicks Edit on a print card with `result = "fail"` and
  `actual_time_s = 3600`
- **THEN** the form opens with the result field set to "fail" and the actual
  time inputs showing 1h 0m

#### Scenario: Edit pre-fills current associations
- **WHEN** the user clicks Edit on a print card linked to project "Enclosure",
  gcode file "lid.gcode", and spool "PLA Black"
- **THEN** the form opens with the project, gcode file, and spool selects
  showing those linked values

#### Scenario: Edited values persist
- **WHEN** the user changes `result` to "success" and saves
- **THEN** `PATCH /nodes/{id}` is called with `{ "meta": { "result": "success", ... } }`
  containing the print's full merged meta, and the card in the list updates
  to show "success"

#### Scenario: Changing the gcode file on edit updates the link
- **WHEN** the user changes the gcode file selection from "lid.gcode" to
  "base.gcode" and saves
- **THEN** the old `PRINTED_AS` edge is deleted and a new `PRINTED_AS` edge
  to "base.gcode" is created

#### Scenario: Changing the project on edit updates the link
- **WHEN** the user changes the project selection to a different project and
  saves
- **THEN** the old `PART_OF` edge is deleted and a new `PART_OF` edge to the
  newly selected project is created

#### Scenario: Adding a spool on edit updates the links
- **WHEN** the user adds a second spool selection on a print that previously
  had one spool, and saves
- **THEN** the print ends up with `USED_SPOOL` edges to both spools

#### Scenario: Cancel does not save
- **WHEN** the user opens Edit, changes a field, then clicks Cancel
- **THEN** no PATCH request is made, no edges are created or deleted, and the
  card retains its original values

### Requirement: Print Time Required on Submit
The Print Log form SHALL require that at least one of `actual_time_s` or
`planned_time_s` is non-zero before allowing submission (on both create and
edit). If both are absent or zero, the form SHALL display an inline error
"Print time is required" and SHALL NOT call the API.

#### Scenario: Inline error when both times are zero
- **WHEN** the user submits the form with both actual time and planned time
  left at 0h 0m (or empty)
- **THEN** an inline error "Print time is required" appears near the time
  inputs and no API call is made

#### Scenario: Valid actual time alone clears the error
- **WHEN** the user enters 1h 0m for actual time and submits
- **THEN** the time validation passes and the form proceeds to the
  association check

#### Scenario: Valid planned time alone is sufficient
- **WHEN** the user enters only a planned time (e.g. 2h 0m) with no actual
  time and submits
- **THEN** the time validation passes

### Requirement: Missing Association Confirmation on Print Log Submit
Before committing a Print log (create or edit) the form SHALL check whether a
project, a gcode file, and at least one filament spool are linked. If any of
these are absent, the form SHALL display a confirmation dialog listing the
missing items ("This print has no [project / gcode file / filament spool] —
save anyway?"). Confirming proceeds with the save; cancelling returns the user
to the form without saving. This is a soft gate — the system SHALL still allow
saving a print with missing associations after confirmation.

#### Scenario: All associations absent triggers full warning
- **WHEN** the user submits a print with no project, no gcode file, and no
  spool selected
- **THEN** a dialog appears: "This print has no project, gcode file, filament
  spool — save anyway?"

#### Scenario: Partial absence lists only missing items
- **WHEN** the user submits a print with a project set but no gcode file and
  no spool
- **THEN** the dialog lists "gcode file, filament spool" (not "project")

#### Scenario: All associations present — no dialog
- **WHEN** the user submits a print with a project, a gcode file, and at
  least one spool all selected
- **THEN** no confirmation dialog is shown and the save proceeds immediately

#### Scenario: Cancel returns to form without saving
- **WHEN** the dialog is shown and the user clicks Cancel
- **THEN** no API call is made and the form remains open with all fields intact

#### Scenario: Confirm proceeds with save
- **WHEN** the dialog is shown and the user clicks "Save anyway"
- **THEN** the print is created/updated and appears in the list

### Requirement: Planned Board Print Logging Uses the Standard Print Entity
The system SHALL allow a planned board entry from the lifecycle build-planning
layer to launch a board-targeted print logging flow. That flow SHALL create the
same `Print` entity already used by the existing Print Log and SHALL NOT
introduce a second print-record type. When board/project context is available,
the board-targeted flow SHALL prefill that context while preserving the current
generic Print Log path for ad-hoc logging. A new board-targeted entry SHALL
prefill and lock its execution GCodeFile to the board target. When editing an
existing planned Print, that lock SHALL be result-sensitive: a successful
planned Print SHALL remain on the board target, while a failed or partial
planned Print MAY retain or change the actual GCodeFile that executed. A
transition to `success` SHALL enforce the board-target match. The UI SHALL
submit the final result and execution GCodeFile for an existing planned Print
in the one atomic server operation required by Graph Data Model, and SHALL
retain the edit form for correction when that operation rejects validation.

#### Scenario: Board-targeted print log reuses Print
- **WHEN** a user starts print logging from a planned board entry
- **THEN** the system opens a contextual flow that still creates a standard
  `Print` record

#### Scenario: Generic print log still exists
- **WHEN** a user wants to log a print that is not tied to a planned board
- **THEN** the existing generic Print Log flow remains available

#### Scenario: Failed planned attempt may record its actual GCode
- **WHEN** a user edits a planned Print with `result = fail` or
  `result = partial`
- **THEN** the GCodeFile selector remains available to retain or record the
  actual execution GCodeFile

#### Scenario: Successful planned print is locked to the board target
- **WHEN** a user creates or edits a planned Print with `result = success`
- **THEN** the execution GCodeFile is locked to and validated against that
  PlannedBoard's target

#### Scenario: Invalid planned-print edit leaves persisted provenance intact
- **GIVEN** a user is editing a failed planned Print that records a
  non-target actual GCodeFile
- **WHEN** the user selects `success` without changing to the board target
- **THEN** the UI receives the atomic operation's validation error, keeps the
  edit form available, and does not leave a changed result or `PRINTED_AS`
  relationship in persisted data

### Requirement: Planned Board Completion Comes From Successful Prints
The system SHALL link a standard `Print` record back to its planned board entry
via `SATISFIES_PLAN` when that print is logged from board context. A planned
board entry SHALL be marked complete on the first linked Print with
`result = success`. Linked
prints with `result = fail` or `result = partial` SHALL NOT complete the board.
If repeated copies of the same `GCodeFile` are required, each planned board
entry SHALL require its own successful Print.

#### Scenario: First successful print completes the board
- **WHEN** a planned board entry receives its first linked Print with
  `result = success`
- **THEN** that planned board entry becomes complete

#### Scenario: Partial print does not complete the board
- **WHEN** a linked Print has `result = partial`
- **THEN** the planned board entry remains pending

#### Scenario: Repeated copies require separate successes
- **WHEN** two planned board entries reference the same `GCodeFile`
- **THEN** each entry remains pending until it has its own linked successful
  Print

### Requirement: Planning Links Stay Out of Lineage Traversal
The `SATISFIES_PLAN` relationship and any related lifecycle-planning links
SHALL be treated as non-derivation relationships. Existing lineage traversal
and lineage graph views SHALL continue to focus on artifact provenance and
SHALL NOT include planning nodes or planning-only relationships unless a
planning-specific view requests them.

#### Scenario: Artifact lineage excludes planning nodes
- **WHEN** lineage is queried for a `Print`, `GCodeFile`, or `Project`
- **THEN** planning-specific nodes and planning-only relationships are not
  included in the normal lineage response

### Requirement: All-Tags Endpoint
The system SHALL expose `GET /meta/tags` returning a sorted, deduplicated list
of every tag string currently applied to any node in the graph.

#### Scenario: Tags from all node types returned
- **WHEN** nodes of types Project and CADFile exist with tags ["fdm", "petg"]
  and ["fdm", "tpu"] respectively
- **THEN** `GET /meta/tags` returns `["fdm", "petg", "tpu"]` (sorted, deduped)

#### Scenario: Empty graph returns empty list
- **WHEN** no nodes have any tags
- **THEN** `GET /meta/tags` returns `[]`

### Requirement: Planned-Board GCode Provenance Backfill
The CLI SHALL provide `migrate-print-execution-model` to inventory and
optionally add missing canonical `SlicedFile --EXPORTED_TO--> GCodeFile`
provenance. A GCodeFile SHALL be eligible only when exactly one SlicedFile is
proven through both `BuildPart --REQUIRES_BOARD--> PlannedBoard --TARGETS-->
GCodeFile` and that same BuildPart's `--REFERENCES--> SlicedFile` edge.
Candidates SHALL be deduplicated by SlicedFile id, and a shared GCodeFile SHALL
receive at most one source edge. A matching existing source edge SHALL be
reported as `already_linked`. When a structurally proven candidate conflicts
with an existing source edge from a different SlicedFile, the migration SHALL
classify the record as `conflict`, preserve all records unchanged, and return
the unresolved nonzero status.

The default command SHALL be a no-write table or JSON inventory. `--yes` SHALL
acquire the application advisory lock, create and verify a SQLite-native
sibling backup, and insert all proven source edges in one transaction. It
SHALL not use labels, paths, timestamps, directories, or other heuristic
context to select a candidate. A missing or ambiguous candidate, or a
conflicting existing source, SHALL remain unchanged and auditable. Reapplying
the migration SHALL not add a duplicate matching source edge.

#### Scenario: Unique planned-board candidate adds source provenance
- **WHEN** a BuildPart references exactly one SlicedFile and owns a
  PlannedBoard that targets a GCodeFile
- **THEN** applying the migration adds
  `SlicedFile --EXPORTED_TO--> GCodeFile` and retains the existing board
  target and direct-print edges

#### Scenario: Shared GCode is deduplicated
- **WHEN** multiple PlannedBoards owned by the same BuildPart target the same
  GCodeFile and that part references one SlicedFile
- **THEN** applying the migration adds one matching source edge

#### Scenario: Missing or ambiguous master remains auditable
- **WHEN** a GCodeFile has no candidate or candidates from more than one
  SlicedFile
- **THEN** the migration reports the finding and makes no graph mutation for
  that GCodeFile

#### Scenario: Reapplying is idempotent
- **WHEN** the matching `SlicedFile --EXPORTED_TO--> GCodeFile` edge already
  exists
- **THEN** applying the migration does not add another matching source edge

#### Scenario: Existing different source remains a conflict
- **WHEN** one SlicedFile is structurally proven for a GCodeFile but a
  different SlicedFile already has an `EXPORTED_TO` edge to that GCodeFile
- **THEN** the migration reports `conflict`, makes no graph mutation for that
  GCodeFile, and returns the unresolved nonzero status

#### Scenario: HDRY rehearsal preserves canonical records
- **WHEN** the HDRY baseline has 231 nodes, 356 edges, 7 `REFERENCES`, 63
  `REQUIRES_BOARD`, 63 PlannedBoard-to-GCode `TARGETS`, 59 GCode-to-Print
  `PRINTED_AS`, and 24 print-only GCodeFiles without candidates
- **THEN** apply adds exactly 53 source edges, ends with 231 nodes and 409
  edges, retains every listed canonical edge count, and leaves the 24
  print-only findings unchanged

### Requirement: Canonical Packaged Printing-Process Ontology

The system SHALL ship the printing-process ontology as application package
data under `tools/print-lineage/src/lineage/`. That packaged Turtle resource
SHALL be the repository's single canonical ontology source; the former
documentation-only copy SHALL be removed, and all repository validation
instructions and documentation references SHALL point to the packaged
resource.

The application SHALL use a pinned RDF parser dependency to load the packaged
resource when the agent semantic layer initializes. It SHALL verify the
literal ontology IRI
`https://schemas.3dp-tracker.dev/ontology/printing-process` and
`owl:versionInfo` `0.4.0`. These expected values SHALL be defined outside the
resource being validated. A missing, malformed, unexpected-IRI, or
unexpected-version resource SHALL log the validation error and disable only
agent initialization; unrelated API endpoints SHALL remain available.

#### Scenario: Packaged ontology is available in the API image

- **WHEN** the application is installed or started in its Docker image
- **THEN** the semantic layer can load the canonical Turtle resource through
  package-resource APIs without relying on a repository-relative `docs/` path

#### Scenario: Invalid packaged ontology disables only the agent

- **GIVEN** the packaged ontology is malformed or fails its expected
  IRI/version check
- **WHEN** the API starts
- **THEN** agent initialization is disabled with a logged validation error
- **AND** unrelated endpoints continue responding normally

#### Scenario: Stale ontology version disables only the agent

- **GIVEN** the packaged ontology reports `owl:versionInfo` `0.3.0`
- **WHEN** the semantic layer validates the resource against its pinned
  `0.4.0` contract
- **THEN** agent initialization is disabled with a version-mismatch diagnostic
- **AND** unrelated API endpoints remain available

### Requirement: Ontology-to-Application Virtual Knowledge Graph

The system SHALL provide a typed in-process virtual knowledge graph that maps
local ontology classes, properties, and state individuals to application
schema definitions and approved read-query capabilities. Each mapping SHALL
record the local IRI, RDF kind, runtime node type or endpoint-qualified edge
identity, metadata field path when applicable, relationship direction,
semantic classification, and user-facing description.

Object-property mappings SHALL be identified by
`(EdgeType, from_node_type, to_node_type)`, not `EdgeType` alone. The VKG
SHALL separately record whether the application lineage traversal currently
follows the relationship. The system SHALL account for every relevant local
class, property, and state individual in a machine-readable ledger as
`mapped`, `intentionally_future`, or `unsupported`.

The ontology SHALL declare `:Planned` as a `:State` individual. The VKG SHALL
map all `ProjectStatus` values: `planned` to `:Planned`, `in_progress` to
`:InProgress`, `blocked` to `:Blocked`, `paused` to `:Paused`, and `complete`
to `:Completed`. It SHALL map Print result values `success`, `fail`, and
`partial` to `:Success`, `:Failed`, and `:Partial` respectively.

#### Scenario: Distinct PART_OF meanings remain distinct

- **WHEN** the VKG resolves the stored `PART_OF` relationship for
  `SlicedFile -> PrinterProject` and for `Print -> Project`
- **THEN** it returns their distinct ontology properties and classifications
- **AND** it records the actual traversal behavior for each without conflating
  the two relationships

#### Scenario: Schema drift prevents agent semantic initialization

- **GIVEN** a mapping names an undeclared ontology IRI, nonexistent runtime
  node/edge type, invalid metadata field, invalid endpoint direction, or an
  unaccounted local ontology term
- **WHEN** semantic mapping validation runs
- **THEN** validation fails with a specific diagnostic before the agent uses
  the mapping

#### Scenario: Planned status has an explicit ontology state

- **WHEN** the agent describes a Project whose status is `planned`
- **THEN** it identifies the normalized ontology state as `Planned`
- **AND** it does not present generic `Pending` as an implicit alias

#### Scenario: Every runtime project status is normalized

- **WHEN** the VKG validates the `ProjectStatus` enum
- **THEN** each valid status has exactly one declared ontology state mapping
- **AND** no valid `ProjectStatus` value is left unmapped

### Requirement: Read-Only Ontology-Guided Agent Tools

The LangGraph agent SHALL expose read-only tools that use the VKG to describe
tracked concepts, explain approved relationship paths, find successful Prints
by FilamentSpool material and brand, report a Project's completed and
incomplete PlannedBoards with target GCodeFiles and fulfillment evidence,
report execution detail for one identified PlannedBoard, and trace an
identified Print from available source design through consumed material.

Each tool SHALL call only explicit parameterized application helpers. No tool
shall accept, generate, or execute arbitrary SQL, SPARQL, or other query text.
Each result SHALL include source nodes and typed semantic evidence for the
ontology concepts and concrete relationships used. For a term ledgered as
`intentionally_future` or `unsupported`, the tool SHALL state that no
corresponding instance data is captured rather than infer data.

Project and board execution results SHALL expose plan fulfillment separately
from Project status and Print result. They SHALL identify the target GCodeFile,
linked attempts, fulfillment state, successful completing Print when present,
and actual material evidence from the completing Print's `USED_SPOOL`
relationships. They SHALL NOT treat filenames or intended material labels as
evidence of actual material use.

A board execution-detail tool SHALL accept one or more stable PlannedBoard
IDs. It MAY also accept an exact board label with optional Project scope.
Duplicate labels SHALL return disambiguation candidates and SHALL NOT be
silently selected.

Project results SHALL expose `completed_boards` and `incomplete_boards`, where
`incomplete_boards` is the union of `Attempted` and `Unstarted`. Counts for
`Satisfied`, `Attempted`, and `Unstarted` SHALL sum to the total board count.
If multiple Prints qualify, all SHALL be represented as completing evidence
and the earliest by `created_at`, then stable node ID, SHALL be the
`primary_completing_print`.

#### Scenario: Canonical execution path is explained

- **WHEN** a user asks how a sliced file becomes a print
- **THEN** the agent explains
  `SlicedFile --EXPORTED_TO--> GCodeFile --PRINTED_AS--> Print`
- **AND** identifies the relationship semantics and traversal behavior from
  the VKG rather than a handwritten prompt block

#### Scenario: Material query is grounded in spool usage

- **GIVEN** successful Print records linked to FilamentSpools through
  `USED_SPOOL`
- **WHEN** a user asks which successful prints used a requested material and
  brand
- **THEN** the agent uses the approved material query helper
- **AND** returns only matching Print and FilamentSpool evidence

#### Scenario: Planned boards use execution completion rules

- **GIVEN** a Project has BuildParts, PlannedBoards, target GCodeFiles, and
  Print attempts
- **WHEN** a user asks which boards remain incomplete and their target GCode
- **THEN** the agent applies the existing result-sensitive board completion
  rule and returns the outstanding boards, targets, and supporting evidence

#### Scenario: Planned boards use execution fulfillment rules

- **GIVEN** a Project has BuildParts, PlannedBoards, target GCodeFiles, and
  Print attempts
- **WHEN** a user asks which boards are complete or incomplete
- **THEN** the agent applies the target-sensitive, result-sensitive board
  fulfillment rule
- **AND** returns the requested board set, targets, attempts, completing
  Prints, fulfillment states, and supporting evidence
- **AND** does not infer board completion from Project status

#### Scenario: Completed-board material comes from the completing Print

- **GIVEN** a satisfied PlannedBoard has a completing Print connected to a
  FilamentSpool through `USED_SPOOL`
- **WHEN** a user asks what filament the completed board used
- **THEN** the agent reports the connected spool as actual-use evidence
- **AND** reports every `USED_SPOOL` spool connected to the primary completing
  Print
- **AND** does not report spools used only by non-completing attempts as the
  board's completion material
- **AND** does not use material-like text in the PlannedBoard or GCodeFile
  label as a substitute

#### Scenario: Missing spool evidence is explicit

- **GIVEN** a satisfied PlannedBoard's completing Print has no `USED_SPOOL`
  relationship
- **WHEN** a user asks what material the board used
- **THEN** the agent states that actual material use is not recorded
- **AND** does not infer a material from filenames or intended settings

#### Scenario: Board follow-up reuses resolved identity

- **GIVEN** a prior exchange identified one or more PlannedBoards with stable
  IDs
- **WHEN** the user asks whether those boards have Prints or are completed
- **THEN** the agent invokes board execution detail for the referenced boards
- **AND** answers from linked attempt and fulfillment evidence
- **AND** does not claim no association without querying that evidence

#### Scenario: Unresolved follow-up reruns scoped resolution

- **GIVEN** a follow-up refers to previously discussed boards but their stable
  IDs cannot be recovered from conversation history
- **WHEN** the Project identity remains known
- **THEN** the agent reruns project execution status and resolves the boards
  within that Project
- **AND** requests disambiguation if labels remain non-unique
- **AND** does not silently choose a board or assert that no Print exists

#### Scenario: Future concept is not fabricated

- **WHEN** a user asks for tracked assembly personnel or formal constraints
- **THEN** the agent explains that the ontology describes a future concept
- **AND** states that the application has no corresponding stored instance data
- **AND** performs no unsupported query

#### Scenario: Ambiguous tracked entity requires disambiguation

- **GIVEN** more than one tracked entity plausibly matches a name used in a
  semantic query
- **WHEN** the agent cannot identify a unique entity from the user message and
  conversation history
- **THEN** it lists disambiguating labels and requests a user selection
- **AND** it does not silently select an entity or run a downstream
  instance-data query for one candidate

### Requirement: Semantic Evidence for Agent Replies

The system SHALL return ontology-grounded evidence separately from node
sources for every agent reply. The existing `sources` field SHALL remain a
list of source nodes. The additive `evidence` field SHALL contain typed
concept, relationship-path, or concrete-edge facts with a human-readable
label, ontology IRI, and any applicable node or edge identifiers.

The Ask AI UI SHALL render evidence with the reply that produced it, separately
from its collapsible source-node list. Each reply's evidence visibility SHALL
be independent of every other reply. The evidence envelope SHALL be documented
as the contract to be persisted by the later `add-agent-session-memory` change.

#### Scenario: Evidence is additive to existing sources

- **WHEN** an ontology-guided query returns a source node and a relationship
  path
- **THEN** the API response preserves that node in `sources`
- **AND** returns the ontology relationship/path in `evidence`
- **AND** a client that reads only `sources` remains compatible

#### Scenario: Evidence renders with the correct chat reply

- **GIVEN** two AI replies contain different evidence lists
- **WHEN** the user expands evidence for one reply
- **THEN** the UI shows only that reply's ontology concepts and paths
- **AND** the other reply's evidence visibility is unchanged

### Requirement: Planned-Board Fulfillment Semantics

The ontology and typed semantic contract SHALL represent fulfillment of a
`PlanArtifact` separately from lifecycle state of a Project and execution
result of a Print.

The ontology SHALL define `PlanFulfillmentState` with the states `Unstarted`,
`Attempted`, and `Satisfied`, and SHALL define `hasFulfillmentState` from
`PlanArtifact` to `PlanFulfillmentState`.

The ontology SHALL define derived relationship `completesPlan` from `Print` to
`PlannedBoard` as a subproperty of `satisfiesPlan`, with inverse
`completedBy`. The application SHALL emit this derived fact only when the
Print is linked to the board through `SATISFIES_PLAN`, has
`meta.result = success`, and is linked through `PRINTED_AS` from the exact
GCodeFile targeted by that board.

The `satisfiesPlan` label and description SHALL identify it as the concrete
attempt association used by the application and SHALL state that the
relationship alone does not prove successful plan fulfillment.

The application SHALL derive fulfillment at query time from authoritative
nodes, metadata, and edges. It SHALL NOT persist fulfillment state or
`completesPlan` as mutable SQLite or RDF instance data.

Structural ambiguity SHALL remain an error rather than a fulfillment state.
Multiple `TARGETS` for one board, multiple `PRINTED_AS` inputs for one Print,
or multiple `SATISFIES_PLAN` board links for one Print SHALL produce the
existing structural-ambiguity failure and SHALL NOT emit `Satisfied` or
`completesPlan`.

When multiple Prints meet the invariant, each SHALL expose `completesPlan`
evidence. The earliest by `created_at`, then stable node ID, SHALL be the
primary completing Print returned by scalar compatibility fields.

#### Scenario: No attempts is unstarted

- **GIVEN** a PlannedBoard has no linked Print attempts
- **WHEN** its fulfillment state is evaluated
- **THEN** the state is `Unstarted`
- **AND** no `completesPlan` evidence is emitted

#### Scenario: Failed or partial attempts are attempted

- **GIVEN** a PlannedBoard has one or more linked Prints and none has
  `result = success`
- **WHEN** its fulfillment state is evaluated
- **THEN** the state is `Attempted`
- **AND** no `completesPlan` evidence is emitted

#### Scenario: Successful mismatched-target attempt is not satisfying

- **GIVEN** a successful Print is linked to a PlannedBoard through
  `SATISFIES_PLAN`
- **AND** the Print was produced from a GCodeFile other than the board's
  target
- **WHEN** fulfillment is evaluated
- **THEN** the state is `Attempted`
- **AND** no `completesPlan` evidence is emitted

#### Scenario: Successful target-matched Print satisfies the board

- **GIVEN** a Print is linked to a PlannedBoard through `SATISFIES_PLAN`
- **AND** the Print has `meta.result = success`
- **AND** the exact GCodeFile targeted by the board links to that Print through
  `PRINTED_AS`
- **WHEN** fulfillment is evaluated
- **THEN** the state is `Satisfied`
- **AND** `Print --completesPlan--> PlannedBoard` and inverse `completedBy`
  evidence are available to the agent

#### Scenario: Structural ambiguity does not become a fulfillment state

- **GIVEN** a PlannedBoard has multiple `TARGETS` edges, or a linked Print has
  multiple `PRINTED_AS` inputs or multiple `SATISFIES_PLAN` board links
- **WHEN** fulfillment is evaluated
- **THEN** evaluation returns the existing structural-ambiguity error
- **AND** does not report the board as `Unstarted`, `Attempted`, or `Satisfied`
- **AND** emits no `completesPlan` evidence

#### Scenario: Multiple qualifying Prints retain deterministic primary

- **GIVEN** more than one Print meets the completion invariant for one board
- **WHEN** fulfillment is evaluated
- **THEN** every qualifying Print has `completesPlan` evidence
- **AND** the earliest Print by `created_at`, then stable node ID, is returned
  as the primary completing Print

#### Scenario: Project completion does not imply board satisfaction

- **GIVEN** a Project has `meta.status = complete`
- **AND** at least one PlannedBoard has no successful target-matched Print
- **WHEN** Project and board state are queried
- **THEN** the Project is reported complete
- **AND** that board is reported `Unstarted` or `Attempted`, not `Satisfied`

#### Scenario: Board satisfaction does not rewrite Project status

- **GIVEN** every PlannedBoard for a Project is `Satisfied`
- **AND** the Project's stored status is not `complete`
- **WHEN** Project and board state are queried
- **THEN** every board is reported `Satisfied`
- **AND** the Project retains its stored lifecycle status

### Requirement: Planned-Board Fulfillment UAT and Use-Case Documentation

The repository SHALL maintain deterministic ontology-agent acceptance coverage
and contributor documentation for completed-board questions and conversational
follow-ups.

The deterministic UAT SHALL cover completed, failed/partial, unstarted,
mismatched-target, missing-spool, structural-ambiguity, multiple-success, and
misleading-filename-material cases. It SHALL verify tool routing, fulfillment
decisions, associated Print facts, target G-code evidence, actual spool
evidence, honest absence reporting, and stable multi-turn entity references.

The ontology-agent UAT guide SHALL document the fulfillment invariant,
Project-versus-board distinctions, use-case descriptions, renderable sequence
diagrams, expected evidence, reproducible deterministic/live commands, and
direct links to the fixture and test sources.

#### Scenario: Observed multi-turn failure is covered

- **GIVEN** a Project with multiple satisfied PlannedBoards and completing
  Prints with spool evidence
- **WHEN** the user asks which boards are complete and follows with “Are those
  completed?” and “Do they have Prints associated with them?”
- **THEN** deterministic agent tests prove each reply uses project or board
  execution tools
- **AND** each answer remains grounded in the same stable board identities
- **AND** completing Print and spool claims are backed by concrete evidence
- **AND** a misleading material token in a G-code filename is ignored in
  favor of the completing Print's `USED_SPOOL` evidence

#### Scenario: UAT documentation links observable sources

- **WHEN** a contributor reviews the completed-board use case
- **THEN** the UAT guide links its deterministic fixture, direct query/tool
  tests, mocked-agent trace, and live smoke selector
- **AND** includes a renderable sequence diagram and expected evidence fields

### Requirement: Contextual Print Log Completion Navigation
When a user starts a new Print from a PlannedBoard on Project Detail, the
Print Log SHALL navigate to the owning Project detail route after every
required Print and association mutation succeeds. The destination SHALL be
constructed from the `project_id` returned by the resolved PlannedBoard
context and SHALL NOT accept an arbitrary caller-controlled return URL.

Failed contextual creation, generic Print creation, and all Print edit flows
SHALL retain their existing in-place Print Log behavior. Missing Project
context SHALL result in no post-save navigation.

#### Scenario: Successful contextual creation returns to Project
- **GIVEN** a new Print flow loaded valid PlannedBoard context with
  `project_id = project-1`
- **WHEN** the Print and all requested association mutations succeed
- **THEN** the application navigates to `/projects/project-1`

#### Scenario: Navigation waits for all mutations
- **GIVEN** a new contextual Print requires Print, GCode, Project,
  PlannedBoard, and spool associations
- **WHEN** one required mutation is still pending
- **THEN** the application does not navigate until that mutation succeeds

#### Scenario: Contextual creation failure remains editable
- **WHEN** any mutation for a new contextual Print fails
- **THEN** the existing error feedback is shown, the form remains available
  for correction, and no navigation occurs

#### Scenario: Generic creation remains in Print Log
- **WHEN** a user successfully creates a Print from generic `/prints` without
  resolved PlannedBoard context
- **THEN** the form closes and reloads in Print Log without navigation

#### Scenario: Print edit remains in Print Log
- **WHEN** a user successfully saves an existing Print, including a Print
  linked to a PlannedBoard
- **THEN** the edit closes and reloads in Print Log without navigation

#### Scenario: Missing Project context is not a return target
- **WHEN** a valid PlannedBoard context has no owning `project_id`
- **THEN** a successful create remains in Print Log and does not construct an
  external or arbitrary destination

