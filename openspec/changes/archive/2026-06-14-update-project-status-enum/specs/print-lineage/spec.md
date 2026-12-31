## MODIFIED Requirements

### Requirement: Project Status is a Server-Defined Enum
The system SHALL define a fixed set of valid Project status values:
`planned`, `in_progress`, `blocked`, `paused`, `complete`. The API SHALL
reject `POST /nodes` and `PATCH /nodes/{id}` requests for Project nodes that
supply a `status` value outside this set with a 422 response. The default
status for a new Project SHALL be `planned`.

#### Scenario: Valid status accepted
- **WHEN** a Project node is created with `meta.status = "in_progress"`
- **THEN** the node is persisted and `GET /nodes/{id}` returns
  `meta.status = "in_progress"`

#### Scenario: Invalid status rejected
- **WHEN** a Project node is created with `meta.status = "winging it"`
- **THEN** the API returns HTTP 422 with a validation error referencing the
  `status` field

#### Scenario: Default status applied
- **WHEN** a Project node is created without a `status` field in meta
- **THEN** `GET /nodes/{id}` returns `meta.status = "planned"`

### Requirement: Project Status Enum Exposed via API
The system SHALL provide `GET /meta/project-statuses` returning an ordered
list of all valid status values and their human-readable labels, so clients
can populate UI controls without hardcoding enum members.

#### Scenario: Statuses endpoint returns full list
- **WHEN** `GET /meta/project-statuses` is called
- **THEN** the response is a JSON array of exactly 5 objects, each with
  `value` and `label` fields, in the order:
  `planned`, `in_progress`, `blocked`, `paused`, `complete`

### Requirement: Status Dropdown in Project Forms
The UI SHALL render the Project `status` field as a dropdown (`<select>`)
populated from `GET /meta/project-statuses`, both on the create form
(Projects page) and the edit form (ProjectDetail page). Free-text entry for
status SHALL NOT be available.

#### Scenario: Create form shows dropdown
- **WHEN** the user opens the Projects page create form
- **THEN** the Status field is a `<select>` with 5 options matching the API
  response, defaulting to "Planned"

#### Scenario: Edit form reflects current value
- **WHEN** the user opens a Project with `status = "blocked"` in the detail
  page
- **THEN** the Status dropdown is pre-selected on "Blocked"

### Requirement: Legacy Status Values Migrated
The system SHALL provide a migration script that updates all existing Project
nodes whose `meta.status` is not a valid `ProjectStatus` value to `in_progress`.
The script SHALL cover any value not in
`{planned, in_progress, blocked, paused, complete}`, including `null`, `""`,
`"designing"`, `"printing"`, and `"in progress"` (with space).

#### Scenario: Migration normalises unknown status
- **WHEN** the migration script runs against a DB containing a Project node
  with `meta.status = "designing"`
- **THEN** that node's status is updated to `in_progress` and the change is
  persisted in SQLite
