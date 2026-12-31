# User Stories and Query Contracts

This artifact turns the approved UAT questions into reviewable interaction
contracts. It defines the boundary between ontology knowledge, application
schema knowledge, and SQLite instance facts before agent implementation begins.

## System Roles

| Role | Responsibility | Must not do |
|---|---|---|
| Ask AI user | Asks concepts, relationships, or lineage questions | Need to know node IDs, edge names, or JSON fields |
| LangGraph agent | Interprets the question, chooses only approved tools, and writes the response | Generate SQL/SPARQL or invent ontology/application facts |
| Virtual knowledge graph | Maps ontology terms to runtime types, fields, paths, and permitted handlers | Store instance data or override SQLite facts |
| Fixed read-only tool | Performs a typed, parameterized application query and emits evidence | Mutate nodes, edges, metadata, or session state |
| SQLite/networkx | Supplies stored nodes, edges, and traversal results | Supply meanings not defined by the VKG |
| Ask AI UI | Renders reply-specific node sources and semantic evidence | Infer or alter semantic paths |

## Target Question Matrix

| Story | User question | VKG interpretation | Permitted tool flow | Required evidence | Observable success |
|---|---|---|---|---|---|
| US-1 Concept discovery | “What is a planned board?” | `:PlannedBoard` → `NodeType.PlannedBoard`; structural links `:requiresBoard`, `:targets` | `describe_concept("PlannedBoard")`; no instance query required | Class IRI, runtime type, metadata fields, named properties | Explains the concept, tracked fields, and relationships without naming an invented field |
| US-2 Relationship explanation | “How does a sliced file become a print?” | `:SlicedFile` → `:exportedTo` → `:GCodeFile` → `:printedAs` → `:Print` | `explain_relationship_path("SlicedFile", "Print")`; no instance query required | Property IRIs, directions, classifications, traversal flags | Returns the canonical path and distinguishes planning links from execution provenance |
| US-3 Semantic material lookup | “Which successful prints used PLA from Egeloo?” | `:Print`, `:FilamentSpool`, `:usedSpool`; normalized `result=success`, spool material/brand | `find_successful_prints_by_material(material="PLA", brand="Egeloo")` | Matching Print/FilamentSpool sources; `usedSpool` concrete-edge evidence | Lists only matching successful attempts; an empty result explicitly says none were found |
| US-4 Plan versus execution | “Which boards for Hydro Tower are incomplete, and what G-code do they target?” | `Project <- REALIZED_BY - BuildPart -> REQUIRES_BOARD -> PlannedBoard -> TARGETS -> GCodeFile`; result-sensitive completion also requires `Print -> SATISFIES_PLAN -> PlannedBoard` and `GCodeFile -> PRINTED_AS -> Print` | Resolve Project, then `get_project_execution_status(project_id)` | Project/part/board/G-code sources; realized-by, required-board, target, satisfaction, and execution evidence | Does not count a failed/partial attempt as completed and identifies each outstanding target |
| US-5 Provenance trace | “Trace Tower base v1 from source design through material.” | SourceLink/CAD/Sliced/GCode/Print/FilamentSpool graph | Resolve Print, then `trace_print_provenance(print_id)` | Returned nodes plus concrete edges and their ontology-property identities | Reports only available links, labels absent links as missing, and does not infer a source |
| US-6 Future concept limit | “Who assembled this part, and what constraints applied?” | `:Personnel`, `:AssembleStep`, `:Constraint` are ledgered as future/unsupported | `describe_concept` or `explain_support_limit`; no instance query | Ontology concept IRIs and capability-limit evidence | Clearly distinguishes ontology support from absent stored data and does not fabricate a person or constraint |

## User Stories

### US-1: Understand a tracked concept

As a maker, I want to ask what a tracker concept means and where its
information is stored, so that I can use the lineage application without
learning implementation terms.

**Acceptance outcome:** the response identifies the ontology class, application
node type, supported metadata fields, and named relationships. It must not
query SQLite merely to define a concept.

### US-2: Understand a workflow relationship

As a maker, I want to ask how two concepts are connected, so that I can tell
execution provenance apart from planning structure.

**Acceptance outcome:** the response returns directed, ontology-named path
segments and states each segment's lineage/organizational classification and
actual traversal behavior.

### US-3: Find records by domain language

As a maker, I want to use material and brand terms instead of JSON field names,
so that I can find the actual print attempts I care about.

**Acceptance outcome:** the agent uses the fixed material query, provides
matching sources and evidence, and never emits a query-language string.

### US-4: Check a build plan against physical execution

As a maker, I want to see incomplete boards and their target G-code, so that I
know what still needs to be printed.

**Acceptance outcome:** the tool traverses the inverse Project ownership edge
(`BuildPart --REALIZED_BY--> Project`) before following board targets.
Completion follows the existing success-plus-target match invariant: a Print
must satisfy the board and be printed from that board's target GCodeFile.
Failed or partial attempts remain evidence but do not complete a board.

### US-5: Audit a printed artifact

As a maker, I want a source-to-material evidence chain for an actual print, so
that I can review its design provenance and consumed spool.

**Acceptance outcome:** the agent presents concrete edges with ontology names,
states which parts of the chain exist, and explicitly identifies any missing
link rather than guessing.

### US-6: Learn a model boundary

As a maker, I want the agent to say when a concept is only planned in the
ontology, so that I do not confuse future capabilities with recorded facts.

**Acceptance outcome:** the agent identifies the future/unsupported concept
and stored-data limitation with no database mutation or fabricated result.

## Question-Routing Rules

| Question shape | Routing decision | Data-access rule |
|---|---|---|
| “What is X?” | Concept discovery | Read semantic mapping only |
| “How does X relate to Y?” | Relationship explanation | Read semantic mapping only |
| “Which/what records…” with material, brand, result, project, or print terms | Domain query | Call exactly the VKG-approved parameterized handler |
| “Trace…” or “where did this come from?” | Provenance trace | Resolve named node, then call approved graph helper |
| A term ledgered future/unsupported | Capability-limit explanation | Do not access instance data unless another supported concept is separately requested |
| Unknown or unsupported request | Graceful decline | Do not generate a fallback query |

If entity resolution returns no match, the agent reports that absence. If it
returns multiple plausible matches, the agent lists disambiguating labels and
asks the user to choose; it MUST NOT silently choose one.

## Response and Evidence Contract

Each response distinguishes three categories:

| Category | Meaning | Response location |
|---|---|---|
| Ontology fact | A concept/property/state definition from packaged Turtle and VKG | `evidence` item with ontology IRI |
| Application-schema fact | The mapped node type, metadata path, or traversal behavior | `evidence` item with ontology IRI and semantic label |
| Instance-data fact | A node or edge returned from SQLite/networkx | Existing `sources` node plus optional concrete-edge `evidence` item |

The user sees node sources and semantic evidence beneath the reply that used
them. A conceptual question can therefore return evidence with an empty
`sources` list; an instance-data question normally returns both.

## Review Checklist

Before implementation, reviewers confirm:

- Every matrix row names a fixed tool and contains no free-form query channel.
- Every tool-to-data boundary has parameterized inputs and read-only behavior.
- Every user-visible path shows ontology direction and runtime traversal
  behavior separately.
- Node sources and semantic evidence remain additive and reply-scoped.
- Future/unsupported terms have a clear response instead of a speculative
  lookup.
