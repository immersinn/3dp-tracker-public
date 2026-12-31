## ADDED Requirements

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

## MODIFIED Requirements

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
