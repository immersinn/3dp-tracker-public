## ADDED Requirements

### Requirement: Build Plan Completion Filtering and Collapse
The build-plan surface on the `Project` detail page SHALL present each
`BuildPart` as an independently collapsible card and SHALL provide a
page-global control to hide completed work. Default expand/collapse state SHALL
be derived from completion: a part is "completed" when it has at least one
`PlannedBoard` and all of its boards are complete; otherwise it is
"incomplete" (including a part with zero boards). Incomplete parts SHALL default
to expanded and completed parts SHALL default to collapsed. A single page-global
"Hide completed" toggle SHALL default to showing all work and SHALL NOT be
persisted across reload or navigation. Summary completion counts SHALL always
reflect all work regardless of the toggle or of any collapse state. This
requirement introduces no backend, model, schema, or API change.

#### Scenario: Incomplete part defaults expanded
- **WHEN** a user opens a project whose part "Base" has 3 boards with 1 pending
- **THEN** the "Base" card is rendered expanded, showing its boards

#### Scenario: Completed part defaults collapsed
- **WHEN** a user opens a project whose part "Lid" has 2 boards, both complete
- **THEN** the "Lid" card is rendered collapsed

#### Scenario: Part with zero boards defaults expanded
- **WHEN** a part "Reservoir" has 0 planned boards
- **THEN** its card defaults to expanded and its burndown reads `0 / 0`

#### Scenario: Hide-completed toggle defaults to showing all
- **WHEN** the project detail page first loads
- **THEN** the "Hide completed" toggle is off and both completed and incomplete
  parts are listed

#### Scenario: Hiding completed removes completed parts and boards
- **GIVEN** a project with completed part "Lid" and incomplete part "Base"
  whose board sequence 1 is complete and sequence 2 is pending
- **WHEN** the user turns on "Hide completed"
- **THEN** the "Lid" card is removed from view and, within the expanded "Base"
  card, board sequence 1 is hidden while board sequence 2 remains visible

#### Scenario: Summary counts ignore the toggle
- **GIVEN** a project showing `Boards: 3 / 5 complete` and `Parts: 1 / 2 complete`
- **WHEN** the user turns on "Hide completed"
- **THEN** the summary header still reads `Boards: 3 / 5 complete` and
  `Parts: 1 / 2 complete`

#### Scenario: View state is not persisted
- **GIVEN** the user turned on "Hide completed" and expanded a collapsed part
- **WHEN** the user reloads the page
- **THEN** the toggle is off again and expand/collapse returns to the
  completion-derived defaults

### Requirement: Build Plan Duration Rollup Semantics
The build-plan summary SHALL report, in addition to completion counts, an
actual-time-spent rollup and a remaining-estimate rollup with explicit
handling of unknown values. Actual time SHALL sum the recorded actual time of
all `Print` attempts linked to a `PlannedBoard` via `SATISFIES_PLAN`, including
`success`, `fail`, and `partial` results, because each attempt represents real
effort. Attempts with no recorded actual time SHALL be excluded from the numeric
actual sum and counted separately. Remaining estimate SHALL be computed only for
incomplete boards; completed boards SHALL contribute zero remaining time. A
board whose remaining estimate cannot be resolved SHALL be excluded from the
numeric remaining sum and counted as an unknown-estimate board. Actual time,
remaining estimate, and unknown counts SHALL roll up at the `BuildPart` and
`Project` level. This rollup SHALL NOT change board or part completion
semantics.

#### Scenario: Actual time sums all attempt results
- **GIVEN** an incomplete board with three linked prints: a `fail` of 1800s, a
  `partial` of 600s, and a `success` was not yet recorded
- **WHEN** the build-plan summary is computed
- **THEN** the board's actual time is `2400s`

#### Scenario: Unknown actual time is excluded and counted
- **GIVEN** a board with two linked prints, one `partial` of 900s and one
  `fail` with no recorded actual time
- **WHEN** the summary is computed
- **THEN** the board's actual time is `900s` and one attempt is counted as
  unknown actual time

#### Scenario: Remaining estimate applies only to incomplete boards
- **GIVEN** a part with a completed board (target estimate 1200s) and an
  incomplete board (resolved estimate 1500s)
- **WHEN** the summary is computed
- **THEN** the part remaining estimate is `1500s`

#### Scenario: Unknown remaining estimate is excluded and counted
- **GIVEN** an incomplete board with no resolvable estimate from any source
- **WHEN** the summary is computed
- **THEN** that board contributes `0` to the numeric remaining sum and is
  counted once as an unknown-estimate board

#### Scenario: Rollups aggregate to part and project
- **GIVEN** a project with one part whose two incomplete boards resolve to 1500s
  and 900s remaining and whose attempts total 2400s actual
- **WHEN** the summary is computed
- **THEN** the part and the project each report `2400s` actual and `2400s`
  remaining
