## ADDED Requirements

### Requirement: Print Time Entry and Display in Hours and Minutes
The Print Log form SHALL accept actual print time and planned print time as
separate hours and minutes inputs rather than raw seconds. The system SHALL
store both values internally as integer seconds (`actual_time_s`,
`planned_time_s`). The print list display SHALL render durations as "Xh Ym",
omitting the hours component when zero and omitting the minutes component when
zero. When both actual and planned times are present on a record, both SHALL
be displayed together.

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
