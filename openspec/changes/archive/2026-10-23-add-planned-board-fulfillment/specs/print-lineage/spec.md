## MODIFIED Requirements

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

## ADDED Requirements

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
