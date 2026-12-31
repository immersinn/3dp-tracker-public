## Context

The printing-process ontology describes the domain but currently resides only
in `docs/`; the FastAPI image cannot load it because its build context is
`tools/print-lineage`. The running application stores instance facts in the
generic SQLite `nodes` and `edges` tables, with type-specific metadata held in
JSON and validated by Pydantic. `agent.py` currently uses a handwritten edge
prompt and broad read-only tools.

The change creates a virtual knowledge graph rather than a second instance
store: ontology and mapping declarations describe meaning and safe access
paths, while SQLite/networkx remains authoritative for project data.

## Goals

- Ship one canonical Turtle ontology with the application and validate it when
  the semantic layer is initialized.
- Explicitly map ontology classes, properties, and states to runtime models,
  fields, and safe query handlers.
- Ground agent answers in ontology-aware node and edge evidence.
- Support all approved UAT slices: concept discovery, relationship explanation,
  semantic material lookup, plan-versus-execution status, provenance traces,
  and future-concept limits.
- Preserve read-only behavior and existing node-source compatibility.

## Non-Goals

- General RDF storage, SPARQL endpoints, SQL generation, OWL reasoning, SHACL,
  or a graph-database migration.
- Replacing the existing `nodes`, `edges`, FTS5, or networkx contracts.
- Session persistence; that belongs to `add-agent-session-memory` after this
  change defines the message evidence envelope.

## Decisions

### Canonical packaged ontology

Move the former documentation-only ontology copy to the mapping-owned,
importlib-resource-safe path
`tools/print-lineage/src/lineage/ontology/printing-process.ttl`, configure it
as package data, and remove the old copy. The package resource is the only
canonical source. Update root validation guidance and documentation links to
validate that resource, and pin the application RDFLib dependency to
`rdflib==7.1.4`, matching the repository ontology validator.

The semantic layer parses the resource at initialization and verifies the
following pinned literals: ontology IRI
`https://schemas.3dp-tracker.dev/ontology/printing-process` and
`owl:versionInfo` `0.3.0`. Adding `:Planned` advances the current `0.2.0`
ontology version to `0.3.0`; validation MUST compare the resource to these
mapping-owned expected values rather than deriving them from the resource being
validated. A parsing or mapping-validation failure disables agent
initialization with an explicit error; it does not make unrelated API endpoints
unavailable. Package and Docker tests must prove the resource is present in
deployed artifacts.

Phase 1 declares this future package path and dependency choice in
`lineage.semantic_contract`; it deliberately does not move the source, add the
application dependency, or configure package data. Those actions remain phase
2 work.

### Typed mapping and term ledger

Mapping declarations are Python typed data, keyed by canonical local IRIs.
Each supported class/property records:

- ontology IRI and RDF kind;
- mapped `NodeType`, or edge identity
  `(EdgeType, from_node_type, to_node_type)`;
- Pydantic metadata field path, when applicable;
- direction, cardinality, lineage/organizational classification, and
  approved query handler; and
- user-facing label and description.

A separate machine-readable ledger accounts for every relevant local ontology
class, property, and state individual as `mapped`, `intentionally_future`, or
`unsupported`. Validation rejects a missing, duplicated, undeclared,
wrong-kind, or runtime-schema-invalid mapping. It must not infer a term's
status from prose in `rdfs:comment`.

The phase-1 declaration module owns the canonical ontology resource path, IRI,
target version, RDFLib requirement, typed query-capability contracts, all
class/property/state mappings, metadata paths, and the complete term ledger.
`PrintResult` is a semantic-contract enum rather than a change to the existing
stored `Print.meta.result` model; it documents the complete supported result
vocabulary pending phase-3 runtime validation.

The endpoint-qualified property key is required because storage
`EdgeType.PART_OF` represents both `SlicedFile -> PrinterProject` and
`Print -> Project`, whose ontology properties and semantic classifications
differ. The mapping records the current graph traversal behavior as a separate
fact, including the organizational `Print -> Project` relationship being
traversed by `LineageGraph`.

### Value normalization

Add `:Planned` as a declared `:State` individual. The mapping records
every `ProjectStatus` value explicitly: `planned -> :Planned`,
`in_progress -> :InProgress`, `blocked -> :Blocked`, `paused -> :Paused`, and
`complete -> :Completed`. It also maps print results
`success`, `fail`, and `partial` to `:Success`, `:Failed`, and `:Partial`.
`:Pending` remains a generic process state rather than an alias for project
planning.

### Safe semantic queries

Semantic tools call explicit, parameterized Python/SQLite helpers only. There
is no tool accepting generated query text. First-release tools cover:

- ontology/schema concept description;
- approved relationship path explanation;
- successful-print lookup by material and brand through `USED_SPOOL`;
- incomplete-board and target-GCode lookup for a named project, using the
  existing result-sensitive completion rule; and
- source-to-material trace for a resolved print.

Each tool returns records and typed semantic evidence. If a concept is ledgered
as future/unsupported, the tool explains that no corresponding application
data is recorded rather than querying or inventing facts.

### Additive agent evidence contract

`ChatResponse.sources` remains a list of source nodes. Add an additive
`evidence` list of typed facts/path segments containing an evidence kind,
human label, ontology IRI, and optional concrete node/edge identifiers.
Existing clients that only read `sources` remain compatible. The frontend
renders the richer evidence separately and per reply.

`add-agent-session-memory` will consume this envelope after the contract is
stable. Its planned `sources_json` storage must become a versioned full-message
evidence representation rather than silently dropping paths.

Phase 1 defines this handoff as `SessionEvidenceEnvelope(schema_version="1.0",
sources, evidence)`. Each `SemanticEvidence` contains its evidence kind, human
label, ontology IRI, and optional concrete node/edge identifiers. The
additive `ChatResponse.evidence` field defaults to an empty list until semantic
tools supply evidence in phase 5, so existing node-source clients remain
compatible.

## Sequence Diagrams

### Semantic layer initialization

```mermaid
sequenceDiagram
    participant API as FastAPI lifespan
    participant Resource as Packaged Turtle resource
    participant RDF as RDFLib parser
    participant VKG as Semantic mapping validator
    participant Agent as LangGraph agent

    API->>Resource: Load with importlib.resources
    Resource-->>API: Turtle bytes
    API->>RDF: Parse Turtle
    RDF-->>API: RDF graph
    API->>VKG: Validate ontology and mapping contract
    alt ontology and mappings valid
        VKG-->>API: Validated context and handlers
        API->>Agent: Construct generated context and tools
        Agent-->>API: Agent enabled
    else validation fails
        VKG-->>API: Diagnostic error
        API->>API: Log error and disable agent
        API->>API: Keep unrelated routes available
    end
```

### Ontology-grounded question lifecycle

```mermaid
sequenceDiagram
    participant User
    participant UI as Ask AI UI
    participant API as POST /agent/chat
    participant Agent as LangGraph ReAct agent
    participant VKG as Semantic mapping
    participant Tool as Fixed read-only tool
    participant DB as SQLite / networkx

    User->>UI: Ask a lineage question
    UI->>API: message + prior history
    API->>Agent: Invoke messages
    Agent->>VKG: Inspect generated semantic context
    VKG-->>Agent: Return approved path and handler
    Agent->>Tool: Invoke typed parameters only
    Tool->>VKG: Resolve ontology meaning and evidence labels
    Tool->>DB: Parameterized application helper
    DB-->>Tool: Nodes, edges, or no matching facts
    Tool-->>Agent: Facts, sources, and typed evidence
    Agent-->>API: Grounded reply
    API-->>UI: reply + sources + evidence
    UI-->>User: Render node sources and path evidence per reply
```

### Planned-versus-executed board status

```mermaid
sequenceDiagram
    participant User
    participant Agent
    participant Resolver as Entity resolver
    participant PlanTool as Plan status tool
    participant VKG as Semantic mapping
    participant DB as SQLite graph data

    User->>Agent: Ask for incomplete Hydro Tower boards
    Agent->>Resolver: Resolve named Project
    Resolver->>DB: Find matching project
    DB-->>Resolver: Hydro Tower Project id
    Resolver-->>Agent: Resolved Project source
    Agent->>PlanTool: Get project execution status
    PlanTool->>VKG: Resolve plan relationship path
    PlanTool->>DB: Read project plan and print attempts
    DB-->>PlanTool: Parts, boards, targets, and attempts
    PlanTool->>PlanTool: Apply completion rule
    PlanTool-->>Agent: Incomplete boards and evidence
    Agent-->>User: Return grounded status
```

## Review Artifacts

`user-stories.md` is the companion review artifact for this design. It maps
each approved user question to its ontology interpretation, permitted tools,
database boundary, evidence, and observable acceptance outcome. Review of that
matrix must precede implementation of semantic tools.

## Branch-built UAT execution

The production API image intentionally omits the test tree and development
dependencies. The Compose API service is a bind-mounted development server,
not an immutable UAT runner. A dedicated named Docker `uat` target SHALL
install the locked development dependencies, application package, packaged
ontology, and UAT test tree from the selected worktree's
`tools/print-lineage` build context.

The runner image SHALL be built from the current branch revision without
source bind mounts. The deterministic UAT command SHALL run without any
environment-file injection and therefore cannot make a provider call. The
live command SHALL run in a separate disposable container only after the
helper verifies all of the following:

- the user explicitly acknowledges the live invocation;
- the user provides an explicit `--env-file` path to the canonical `tools/.env`;
- `AGENT_PROVIDER` is `openai` or `anthropic`;
- `AGENT_MODEL` is present; and
- the selected provider's matching credential is present.

The helper SHALL inspect presence only and SHALL NOT print, source, or
otherwise expose credential values. It SHALL pass the environment file with
Docker's runtime `--env-file` option, set `RUN_LIVE_AGENT_TESTS=1` only for the
live container, and never use credential Docker `ARG` or `ENV` instructions.
The Docker context SHALL exclude environment files as defense in depth.

The Phase 7 stage gate requires both the branch-built deterministic UAT result
and a passing configured live-provider smoke result. The two outcomes SHALL be
reported separately: a live failure or skip cannot be represented as a
deterministic failure, and a deterministic pass cannot satisfy the live
requirement.

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| Ontology, mappings, and Pydantic models drift | Validate RDF terms, term-ledger coverage, enums, endpoint-qualified edge mappings, and metadata paths in tests and agent initialization. |
| Packaged ontology missing in container/distribution | Test `importlib.resources` access from package installation and Docker image. |
| Agent conflates semantic and instance facts | Require typed evidence and distinguish conceptual descriptions from database query results in prompt/tool contracts. |
| LLM constructs untrusted queries | Expose only fixed parameterized handlers; test that no tool accepts a query-language string. |
| Session-memory implements an incompatible payload | Sequence it after this evidence contract and document the complete envelope. |
| UAT runner loads the wrong checkout or leaks credentials | Build only the invoking worktree as context, require an explicit runtime environment-file path, exclude environment files from Docker context, and use no credential build arguments. |
| Required live smoke becomes an accidental provider call | Make deterministic mode the default; require a distinct acknowledgement plus valid provider configuration before Docker starts the live test. |

## Migration Plan

1. Relocate the repository-owned Turtle source into application package data
   and update all project references in the same change.
2. Add the new `:Planned` state as an additive ontology change; it does not
   alter existing SQLite records.
3. Add semantic modules and additive chat response evidence.
4. Roll back by reverting the change; no instance database migration or data
   transformation is required.

## Open Questions

None. The approved scope fixes the in-process VKG, packaged Turtle source,
runtime RDF dependency, explicit planned state, chat UI evidence, and
session-memory sequencing.
