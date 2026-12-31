## ADDED Requirements

### Requirement: File Scanner UI on Tools Page
The application SHALL provide a `/tools` route with a "Tools" nav entry. The
Tools page SHALL contain a "Scan Directory" panel where the user can enter a
container-relative root directory path and trigger the existing `POST /scan`
endpoint. The UI SHALL display each scan suggestion with its detected node type,
label, and full path. For each suggestion the user SHALL be able to:
(a) **Create node** — submit `POST /nodes` with the suggestion's `type`, `label`,
`path`, and `meta`; (b) **Link to existing** — select an existing node of the
same type (filtered by label match) and update it via `PATCH /nodes/{id}` with
the suggestion's `path` (retroactive backfill); (c) **Skip** — dismiss the row.
After a Create or Link action the row SHALL be marked as done and its actions
disabled.

#### Scenario: Scan returns results for a valid directory
- **WHEN** the user enters `/data/3d-printer-learn/` and clicks Scan
- **THEN** the UI calls `POST /scan {"root": "/data/3d-printer-learn/"}` and
  displays a list of suggestions, each with a type badge, label, and full path

#### Scenario: Scan shows error for invalid directory
- **WHEN** the user enters a path that is not a directory and clicks Scan
- **THEN** the UI shows an error message and no result list is rendered

#### Scenario: Create node from scan suggestion
- **WHEN** the user clicks "Create node" on a GCodeFile suggestion with
  `path = "/data/3d-printer-learn/lid_v3.gcode"`
- **THEN** `POST /nodes` is called with `{ type: "GCodeFile", label: "lid_v3",
  path: "/data/3d-printer-learn/lid_v3.gcode", meta: {...} }` and the row is
  marked done

#### Scenario: Link scan suggestion to existing node (backfill)
- **WHEN** the user selects an existing GCodeFile node from the "Link to
  existing" dropdown and confirms
- **THEN** `PATCH /nodes/{id}` is called with `{ path: "<suggestion path>" }`
  and the row is marked done

#### Scenario: Skip dismisses the row
- **WHEN** the user clicks Skip on a suggestion
- **THEN** that row is removed from the result list without any API call

## MODIFIED Requirements

### Requirement: GCode File Browser Shortcut in Print Log Form
The Print Log form SHALL provide a "Browse…" file picker
(`<input type="file" accept=".gcode,.3mf">`) alongside the GCode file
dropdown. When a file is selected via the picker the system SHALL:
(a) search existing GCodeFile nodes for a case-insensitive label match on the
filename; (b) if matched, auto-select that node and display a confirmation;
(c) if not matched, display an inline prompt offering to register the file as a
new GCodeFile node. The registration prompt SHALL include an optional "Full path
on disk" text input; if provided, its value SHALL be sent as `path` in the
`POST /nodes` body — if left empty, `path` defaults to `null`. The dropdown
SHALL remain functional and take precedence when changed manually after a browse
action.

#### Scenario: Browser auto-matches existing GCodeFile node
- **WHEN** the user browses to "lid_v2.gcode" and a GCodeFile node labelled
  "lid_v2.gcode" already exists
- **THEN** that node is auto-selected in the dropdown and a "✓ lid_v2.gcode
  matched" message is shown

#### Scenario: Unmatched file offers registration with optional path
- **WHEN** the user browses to "base_plate.gcode" and no GCodeFile node with
  that label exists
- **THEN** an inline prompt appears with a "Register" button and an optional
  "Full path on disk" text input

#### Scenario: Registration with path persists path on node
- **WHEN** the user enters `/data/prints/base_plate.gcode` in the path input
  and confirms registration
- **THEN** `POST /nodes` is called with `{ type: "GCodeFile",
  label: "base_plate.gcode", path: "/data/prints/base_plate.gcode", meta: {} }`
  and the new node is auto-selected in the dropdown

#### Scenario: Registration without path creates node with null path
- **WHEN** the user confirms registration without filling in the path input
- **THEN** `POST /nodes` is called with `{ type: "GCodeFile",
  label: "base_plate.gcode", meta: {} }` and `path` is null on the new node

#### Scenario: Manual dropdown change clears browse state
- **WHEN** the user browses to a file (matched or unmatched) and then changes
  the dropdown selection manually
- **THEN** the match/prompt message is cleared
