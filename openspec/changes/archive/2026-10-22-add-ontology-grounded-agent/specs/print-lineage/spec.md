## ADDED Requirements

### Requirement: Canonical Packaged Printing-Process Ontology

The system SHALL ship the printing-process ontology as application package
data under `tools/print-lineage/src/lineage/`. That packaged Turtle resource
SHALL be the repository's single canonical ontology source; the former
documentation-only copy SHALL be removed, and all
repository validation instructions and documentation references SHALL point to
the packaged resource.

The application SHALL use a pinned RDF parser dependency to load the packaged
resource when the agent semantic layer initializes. It SHALL verify the
literal ontology IRI
`https://schemas.3dp-tracker.dev/ontology/printing-process` and
`owl:versionInfo` `0.3.0`. These expected values SHALL be defined outside the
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

- **GIVEN** the packaged ontology reports `owl:versionInfo` `0.2.0`
- **WHEN** the semantic layer validates the resource against its pinned
  `0.3.0` contract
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
by FilamentSpool material and brand, report a Project's incomplete
PlannedBoards and target GCodeFiles, and trace an identified Print from
available source design through consumed material.

Each tool SHALL call only explicit parameterized application helpers. No tool
shall accept, generate, or execute arbitrary SQL, SPARQL, or other query text.
Each result SHALL include source nodes and typed semantic evidence for the
ontology concepts and concrete relationships used. For a term ledgered as
`intentionally_future` or `unsupported`, the tool SHALL state that no
corresponding instance data is captured rather than infer data.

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

## MODIFIED Requirements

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
