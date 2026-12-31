## Context

`PlannedBoard` is a `PlanArtifact`. Its completion is not a stored status:
`SemanticQueryService` derives completion from a `Print` linked through
`SATISFIES_PLAN`, the Print's `result = success`, and a `PRINTED_AS` path from
the same `GCodeFile` targeted by the board.

The ontology has the necessary classes and structural relationships, but
`hasState` applies only to `MakeProject`, `MakeTarget`, and `ExecutionStep`.
It therefore cannot describe fulfillment of a `PlanArtifact`. The current
`satisfiesPlan` property is also used for failed and partial attempts in
application data, so the existence of that edge alone cannot mean that the
plan was completed.

The current project execution tool returns every board with a Boolean
`completed` field and successful Print where available, but its user-facing
contract and summary emphasize incomplete boards. It does not return spool
usage with each completed board and there is no direct board-detail tool. This
leaves the LLM to compose multiple broad searches and makes multi-turn
references fragile.

## Goals

- Make plan fulfillment a first-class ontology and semantic-contract concept.
- Preserve the existing result-sensitive, target-sensitive completion
  invariant as the single authoritative rule.
- Give the agent one safe path for project-wide and board-specific execution
  questions, including actual material evidence.
- Distinguish Project lifecycle status, PlannedBoard fulfillment, Print
  result, and physical artifacts in prompts, tools, evidence, and docs.
- Reproduce the observed multi-turn failure deterministically and prevent its
  recurrence.

## Non-Goals

- Persisting a board completion flag or fulfillment-state edge.
- Renaming or migrating the stored `SATISFIES_PLAN` edge.
- Treating a PlannedBoard as an executed activity or physical artifact.
- Inferring material from a G-code filename or intended slicer material.
- General conversational memory, entity embeddings, or autonomous query
  planning.
- OWL rule execution, SHACL, SPARQL, or general-purpose SQL generation.

## Decisions

### Plan fulfillment has a dedicated state vocabulary

Add `PlanFulfillmentState` as a subclass of `State` and add the individuals:

- `Unstarted`: no Print is linked to the PlannedBoard.
- `Attempted`: one or more linked Prints exist, but none meets the completion
  invariant.
- `Satisfied`: at least one linked Print meets the completion invariant.

Add `hasFulfillmentState` with domain `PlanArtifact` and range
`PlanFulfillmentState`. This avoids broadening generic `hasState` to every plan
artifact and avoids conflating an execution result with plan fulfillment.

These states are derived query results. The application SHALL NOT write them
to SQLite or materialize them as RDF instance triples.

### Attempt evidence and completion evidence remain distinct

The stored `SATISFIES_PLAN` edge remains the concrete association between a
Print attempt and a PlannedBoard. The existing ontology property
`satisfiesPlan` continues to describe that application edge for compatibility,
but its description SHALL state that the edge alone does not prove successful
fulfillment.

Add `completesPlan` as a derived subproperty of `satisfiesPlan`, with domain
`Print` and range `PlannedBoard`, plus inverse property `completedBy`. A
`completesPlan` fact is emitted only when all of these conditions hold:

1. `Print --SATISFIES_PLAN--> PlannedBoard`.
2. `Print.meta.result == "success"`.
3. `PlannedBoard --TARGETS--> GCodeFile`.
4. The same `GCodeFile --PRINTED_AS--> Print`.

Failed, partial, unstarted, targetless, and mismatched-target cases do not
produce `completesPlan`, even if an attempt edge exists.

Structural ambiguity is not a fulfillment state. A board with multiple
`TARGETS` edges, a Print with multiple `PRINTED_AS` inputs, or a Print linked
to multiple boards through `SATISFIES_PLAN` SHALL produce the existing
structural-ambiguity error and SHALL NOT be reported as `Satisfied`.

If more than one Print legitimately meets the completion invariant, every
qualifying Print may carry derived `completesPlan` evidence. The scalar
`primary_completing_print` SHALL be the earliest qualifying Print by
`created_at`, then stable node ID, matching current deterministic behavior.

OWL alone cannot enforce the same-GCode identity condition conveniently. The
ontology SHALL document the invariant, while a typed application rule in the
semantic contract SHALL validate and calculate it deterministically.

### Board execution results are explicit and composable

Project-level results SHALL expose:

- `completed_boards` and `incomplete_boards`;
- completed, attempted, unstarted, and total counts;
- each board's `fulfillment_state`;
- target G-code;
- all linked Print attempts;
- the successful completing Print, if any;
- all qualifying completing Prints and a deterministic
  `primary_completing_print`;
- actual G-code evidence for attempts; and
- spools connected to the completing Print through `USED_SPOOL`.

They SHALL retain `missing_segments` for incomplete structural paths.
`incomplete_boards` is the union of `Attempted` and `Unstarted`; the
`Satisfied`, `Attempted`, and `Unstarted` counts must sum to total boards.

A board-level query SHALL accept one or more PlannedBoard IDs, or an exact
label with optional Project scope, and return the same detail for each board.
Labels SHALL be scoped by Project when that identity is known. Ambiguous
labels require disambiguation and SHALL NOT be silently selected.

The material list is evidence about the primary completing Print, not an
interpretation of the target filename. All spools linked to that Print through
`USED_SPOOL` SHALL be listed. Spools used only by failed, partial, mismatched,
or later non-primary attempts SHALL NOT be represented as the board's
completion material. If no `USED_SPOOL` edge is present, the result SHALL
report absent material evidence.

### Agent routing uses execution semantics, not lexical shortcuts

Generated context and tool guidance SHALL distinguish:

- Project lifecycle status (`Project.meta.status`);
- plan fulfillment (`PlannedBoard` derived state);
- Print result (`Print.meta.result`); and
- actual consumed material (`Print --USED_SPOOL--> FilamentSpool`).

Questions using phrases such as "completed boards", "printed boards",
"outstanding boards", "did these print", or "what filament did those use"
SHALL route through the project or board execution tool. Broad search and
Project-status listing are not authoritative completion checks.

For follow-ups referring to boards named in the prior exchange, the agent
SHALL use the supplied conversation history to reuse the resolved board or
project identity and invoke a board execution query. It SHALL not claim that
no Print association exists without querying the execution evidence.
If stable board IDs cannot be recovered from history, the agent SHALL rerun
project execution status or request disambiguation rather than assert absence.

### Existing evidence envelope remains compatible

The `SessionEvidenceEnvelope(schema_version="1.0", sources, evidence)` shape
does not change. New concept, relationship, and concrete-edge evidence uses
the existing `SemanticEvidence` representation. No session-memory work is
included.

### UAT and use-case documentation are release gates

The deterministic acceptance fixture SHALL include:

- one Project with multiple completed PlannedBoards;
- successful Prints linked to the correct target G-code;
- failed or partial attempts;
- a mismatched-target attempt;
- `USED_SPOOL` evidence for successful Prints; and
- a G-code filename containing a misleading material token that differs from
  the completing Print's recorded spool; and
- at least one completed Print without spool evidence to verify honest
  absence reporting.

The agent-level regression SHALL exercise an initial question and follow-ups:

1. Which boards for the named project are complete, and what filament did
   their successful Prints use?
2. Are those boards completed?
3. Do they have Prints associated with them?
4. Which G-code and successful Print completed each board?

The repository UAT guide SHALL document this use case, its expected evidence,
the distinction between Project and board completion, a renderable sequence
diagram, deterministic and live commands, and direct links to fixture/test
sources.

## Sequence Diagrams

### Deriving one board's fulfillment

```mermaid
sequenceDiagram
    participant Agent
    participant Tool as Board execution tool
    participant Rule as Fulfillment rule
    participant DB as SQLite graph

    Agent->>Tool: Get board execution detail
    Tool->>DB: Read board target and linked Print attempts
    DB-->>Tool: TARGETS, SATISFIES_PLAN, PRINTED_AS, results
    Tool->>Rule: Evaluate each attempt against target
    alt successful matching Print exists
        Rule-->>Tool: Satisfied + completesPlan evidence
        Tool->>DB: Read USED_SPOOL for completing Print
        DB-->>Tool: Spool evidence or empty result
    else linked attempts but none completes
        Rule-->>Tool: Attempted
    else no linked attempts
        Rule-->>Tool: Unstarted
    end
    Tool-->>Agent: Explicit state, sources, and evidence
```

### Multi-turn completed-board question

```mermaid
sequenceDiagram
    participant User
    participant Agent
    participant ProjectTool as Project execution tool
    participant BoardTool as Board execution tool
    participant DB as SQLite graph

    User->>Agent: Which project boards are complete and what filament did they use?
    Agent->>ProjectTool: Resolve project and execution status
    ProjectTool->>DB: Read plans, attempts, targets, Prints, and spools
    DB-->>ProjectTool: Board fulfillment evidence
    ProjectTool-->>Agent: Completed boards and material evidence
    Agent-->>User: Grounded board list
    User->>Agent: Do those boards have Prints?
    Agent->>BoardTool: Reuse referenced board identities
    BoardTool->>DB: Verify attempt and completion edges
    DB-->>BoardTool: Associated Prints and target evidence
    BoardTool-->>Agent: Board-specific facts
    Agent-->>User: Confirm with Print evidence
```

## Risks and Mitigations

- **Risk: `satisfiesPlan` sounds stronger than stored behavior.**
  Mitigation: explicitly document it as attempt association and reserve
  `completesPlan` for successful target-matched fulfillment.
- **Risk: derived state drifts from existing UI completion behavior.**
  Mitigation: enumerate the agent queries, API build-plan summary, and burndown
  consumers; extract or reuse one fulfillment evaluator; and test all callers
  against the same case matrix.
- **Risk: tool payload growth overwhelms the model for large projects.**
  Mitigation: support completed/incomplete filters and board-level detail;
  return compact records while retaining typed evidence.
- **Risk: duplicate board labels make follow-ups unsafe.**
  Mitigation: retain stable IDs in tool results and require disambiguation for
  unresolved exact labels.
- **Risk: material intent is confused with actual material use.**
  Mitigation: only `USED_SPOOL` from the completing Print can support actual
  material claims; missing edges are reported explicitly.

## Migration Plan

1. Bump the packaged ontology to `0.4.0` and update pinned validation.
2. Add and validate the new ontology terms and typed derived rule.
3. Reuse the rule in project and board execution queries.
4. Update tools and generated routing context.
5. Add deterministic regression coverage and documentation.
6. Run the complete ontology-agent Docker UAT and opt-in live smoke.

No SQLite migration or data backfill is required.

## Open Questions

None. Term names and rule boundaries are fixed by this proposal; implementation
feedback that requires changing them must update and reapprove the proposal.
