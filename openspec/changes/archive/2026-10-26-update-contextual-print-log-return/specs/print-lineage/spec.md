## ADDED Requirements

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
