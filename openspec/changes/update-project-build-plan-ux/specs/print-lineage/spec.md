## ADDED Requirements

### Requirement: Build-Plan Summary Exposes Duration Fields
The `GET /projects/{project_id}/build-plan` endpoint SHALL return duration
analytics fields alongside the existing completion fields, computed server-side
within the existing build-plan summary so the frontend remains a renderer. Each
board entry SHALL report its summed actual time (`actual_time_s`), its remaining
estimate for incomplete boards (`remaining_estimate_s`), the source used for
that estimate (`remaining_estimate_source`), and whether its estimate is unknown
(`estimate_unknown`). Each `BuildPlanPartSummary` and the top-level
`BuildPlanSummary` SHALL report rolled-up `actual_time_s`, `remaining_estimate_s`,
a `boards_unknown_estimate` count, and an `attempts_unknown_actual` count. All
duration values SHALL be expressed in whole seconds and MAY be null/zero when
not applicable.

#### Scenario: Endpoint returns board-level duration fields
- **WHEN** a client requests the build plan for a project with one incomplete
  board that has a linked `partial` print of 600s and a resolvable 1500s estimate
- **THEN** the board entry includes `actual_time_s = 600`,
  `remaining_estimate_s = 1500`, and `estimate_unknown = false`

#### Scenario: Endpoint returns part and project rollups
- **WHEN** a client requests a build plan whose single part has boards summing to
  2400s actual and 1500s remaining
- **THEN** the part summary and the project summary each report
  `actual_time_s = 2400` and `remaining_estimate_s = 1500`

#### Scenario: Completed board reports zero remaining
- **WHEN** a board is complete
- **THEN** its `remaining_estimate_s` is `0` and it is not counted in
  `boards_unknown_estimate`

### Requirement: Actual-Time Rollup From All Planned-Board Print Attempts
The build-plan summary SHALL compute a board's actual time by summing the
`actual_time_s` of every `Print` linked to that `PlannedBoard` via
`SATISFIES_PLAN`, regardless of the print's `result` (`success`, `fail`, or
`partial`). Prints with a null `actual_time_s` SHALL NOT contribute to the
numeric sum and SHALL be counted toward `attempts_unknown_actual`. This rollup
SHALL be independent of completion: including a failed or partial attempt's time
SHALL NOT complete or reopen a board.

#### Scenario: Failed and partial attempts count toward actual time
- **GIVEN** a board with a `fail` print of 1800s and a `partial` print of 600s
- **WHEN** the summary is computed
- **THEN** the board's `actual_time_s` is `2400`

#### Scenario: Null actual time counted as unknown attempt
- **GIVEN** a board with a `partial` print of 900s and a `fail` print with no
  recorded actual time
- **WHEN** the summary is computed
- **THEN** the board's `actual_time_s` is `900` and `attempts_unknown_actual`
  includes that attempt

#### Scenario: Actual-time rollup does not affect completion
- **GIVEN** an incomplete board with only `fail`/`partial` attempts totaling
  2400s
- **WHEN** the summary is computed
- **THEN** the board remains pending and burndown is unchanged

### Requirement: PlannedBoard Explicit Duration Estimate
`PlannedBoardMeta` SHALL include an optional non-negative
`estimated_time_s` field stored in the existing metadata JSON. The Project
Detail board-adder flow SHALL allow the user to author that value through
optional hours/minutes inputs.

#### Scenario: Explicit board estimate is authored
- **WHEN** a user adds a PlannedBoard with an estimate of 2h 15m
- **THEN** the board is created with `meta.estimated_time_s = 8100`

#### Scenario: Explicit board estimate is optional
- **WHEN** a user adds a PlannedBoard without entering an estimate
- **THEN** board creation succeeds with `meta.estimated_time_s = null`

### Requirement: Remaining-Estimate Source Resolution
For each incomplete board, the build-plan summary SHALL resolve a remaining
estimate using the precedence: `PlannedBoard.meta.estimated_time_s`, then
target `GCodeFile.meta.estimated_time_s`, then a duration parsed from the
target's filename. The filename fallback SHALL apply only when stored GCode
metadata is absent and SHALL recognize only a clearly delimited terminal
`HhMm` duration before the extension (for example `..._12h36m.gcode`). It
SHALL NOT reuse an unanchored match or guess ambiguous/bare numbers. When no
source resolves, the board's estimate SHALL
be marked unknown, excluded from the numeric remaining sum, and counted in
`boards_unknown_estimate`. `remaining_estimate_source` SHALL identify which
source was used (or `unknown`).

#### Scenario: Explicit estimate wins
- **GIVEN** an incomplete board with `meta.estimated_time_s = 1000` whose target
  GCodeFile also has `estimated_time_s = 1500`
- **WHEN** the summary is computed
- **THEN** `remaining_estimate_s = 1000` and
  `remaining_estimate_source = planned_board`

#### Scenario: GCode metadata used when no explicit estimate
- **GIVEN** an incomplete board with no explicit estimate whose target
  GCodeFile has `estimated_time_s = 1500`
- **WHEN** the summary is computed
- **THEN** `remaining_estimate_s = 1500` and
  `remaining_estimate_source = gcode_metadata`

#### Scenario: Filename trailing HhMm parsed as fallback
- **GIVEN** an incomplete board with no explicit estimate whose target
  GCodeFile has no `estimated_time_s` and is named `body_ECC_0.4_PLA0.2_12h36m.gcode`
- **WHEN** the summary is computed
- **THEN** `remaining_estimate_s = 45360` and
  `remaining_estimate_source = filename`

#### Scenario: Ambiguous filename yields unknown estimate
- **GIVEN** an incomplete board whose target GCodeFile has no `estimated_time_s`
  and a name with no clearly delimited trailing `HhMm` duration
- **WHEN** the summary is computed
- **THEN** the board is marked `estimate_unknown = true`, contributes `0` to the
  remaining sum, and increments `boards_unknown_estimate`

### Requirement: Build-Plan Duration Display
The Build Plan surface on the `Project` detail page SHALL render the actual-time
and remaining-estimate rollups at the part and project level, formatted in hours
and minutes consistent with existing print-time display, and SHALL show an
explicit count of boards with unknown estimates wherever a remaining estimate is
displayed. A remaining value of zero SHALL be visually distinguishable from an
unknown estimate.

#### Scenario: Part and project durations render in hours and minutes
- **WHEN** a project's remaining estimate is `45360s` and actual is `2400s`
- **THEN** the surface shows remaining `12h 36m` and actual `40m`

#### Scenario: Unknown-estimate count is shown
- **GIVEN** a project with 2 incomplete boards whose estimates cannot be resolved
- **WHEN** the build plan renders
- **THEN** the surface shows an explicit indicator that 2 boards have unknown
  estimates

#### Scenario: Zero remaining distinguished from unknown
- **GIVEN** a fully completed part (remaining `0`) and a part with an
  unknown-estimate board
- **WHEN** the build plan renders
- **THEN** the completed part shows a `0` remaining value while the other part
  shows an unknown-estimate indicator rather than `0`
