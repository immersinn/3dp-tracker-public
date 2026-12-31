# Ontology-Grounded Agent UAT

## Purpose and scope

This guide is the repository acceptance reference for the ontology-grounded
lineage agent. It ties the six approved user questions to deterministic test
evidence, the semantic implementation, and the optional live-model smoke
check. The canonical acceptance contract remains the
[user-story query contract](../openspec/changes/add-ontology-grounded-agent/user-stories.md).

Scope is limited to read-only semantic discovery, fixed parameterized queries,
reply-scoped sources, and typed evidence. It verifies the implemented mapping
between the packaged ontology and the existing SQLite/networkx application
data.

## Planned-board fulfillment invariant

A `PlannedBoard` is `Satisfied` only when at least one recorded `Print`:

1. has `meta.result == "success"`;
2. points to that board through `SATISFIES_PLAN`; and
3. is the target of `PRINTED_AS` from the exact `GCodeFile` selected by the
   board's `TARGETS` edge.

Any linked attempt without all three facts leaves the board `Attempted`.
No linked attempt leaves it `Unstarted`. Failed, partial, targetless, and
mismatched-target Prints never satisfy a board. Multiple targets, owners,
actual G-codes, or satisfied boards where the contract requires one are
structural errors, not fulfillment states.

Actual material is a separate fact: it comes only from the primary completing
Print's `USED_SPOOL` edge to a `FilamentSpool`. A G-code filename or intended
material metadata must not be reported as consumed filament. The deterministic
fixture makes this observable: the completing base Print uses Egeloo PLA while
its target is deliberately named
`Tower base PETG misleading filename.gcode`.

### Project status is not board fulfillment

`Project.meta.status` is a stored lifecycle value such as `in_progress` or
`complete`. `PlannedBoard` fulfillment is derived per board from execution
evidence. A complete Project can contain an attempted or unstarted board, and
satisfied boards do not mutate the Project status. Questions about a Project
and questions about its boards therefore use different facts and must not be
answered interchangeably.

Non-goals:

- accepting model-authored SQL or SPARQL;
- mutating graph data, ontology data, or session state;
- treating a live-model result as a substitute for deterministic tests; or
- claiming that future ontology concepts have stored application facts.

## Canonical artifacts

- Semantic mappings and approved capabilities:
  [`semantic_contract.py`](../tools/print-lineage/src/lineage/semantic_contract.py)
- Fixed parameterized query handlers:
  [`semantic_queries.py`](../tools/print-lineage/src/lineage/semantic_queries.py)
- Mapping-only explanations and support limits:
  [`semantic_explanations.py`](../tools/print-lineage/src/lineage/semantic_explanations.py)
- Packaged canonical ontology:
  [`printing-process.ttl`](../tools/print-lineage/src/lineage/ontology/printing-process.ttl)
- Deterministic UAT seed:
  [`seed_ontology_agent_uat.py`](../tools/print-lineage/tests/fixtures/seed_ontology_agent_uat.py)
- Deterministic UAT tests:
  [`test_ontology_agent_uat.py`](../tools/print-lineage/tests/test_ontology_agent_uat.py)
- Opt-in live-model smoke:
  [`test_ontology_agent_live.py`](../tools/print-lineage/tests/live/test_ontology_agent_live.py)
- Planned-board fulfillment use cases:
  [`use-cases.md`](../openspec/changes/add-planned-board-fulfillment/use-cases.md)
- Branch-isolated Docker UAT runner:
  [`ontology-agent-uat` skill](../.github/skills/ontology-agent-uat/SKILL.md)

## UAT use cases

| UAT | User question | Expected behavior | Required evidence |
|---|---|---|---|
| 1. Concept discovery | "What is a planned board?" | Describe `PlannedBoard` from the semantic mapping without an instance-data query. Identify its runtime node type, supported metadata, and named relationships. | Ontology class IRI; application-schema mapping evidence; an empty `sources` list is valid. |
| 2. Relationship explanation | "How does a sliced file become a print?" | Return the directed `SlicedFile --exportedTo--> GCodeFile --printedAs--> Print` path. Distinguish semantic classification from whether each edge is traversed by lineage. | Property IRIs, direction, runtime edge identity, classification, and traversal flags; an empty `sources` list is valid. |
| 3. Semantic material lookup | "Which successful prints used PLA from Egeloo?" | Use only `find_successful_prints_by_material(material="PLA", brand="Egeloo")`. Return matching successful attempts only; state explicitly when none match. | Print and spool sources plus concrete `usedSpool` edge evidence. |
| 4. Plan versus execution | "Which boards for Hydro Tower are incomplete, and what G-code do they target?" | Resolve the named project without silently choosing an ambiguous match. Follow `REALIZED_BY`, `REQUIRES_BOARD`, and `TARGETS`; count a board complete only when a successful `SATISFIES_PLAN` print was made from its target G-code. Failed and partial attempts remain incomplete evidence. | Project, part, board, G-code, and attempt sources; realized-by, required-board, target, satisfaction, and execution evidence. |
| 5. Provenance trace | "Trace Tower base v1 from source design through material." | Resolve the print, then return only recorded SourceLink/CAD/Sliced/GCode/Print/FilamentSpool links. Identify missing segments rather than inferring them. | Concrete node and edge evidence with ontology-property identities; explicit missing-segment evidence when applicable. |
| 6. Future-concept limit | "Who assembled this part, and what constraints applied?" | Explain that `Personnel`, `AssembleStep`, and `Constraint` are future or unsupported concepts with no recorded application data. Do not query for or fabricate a person or constraint. | Capability-limit evidence with the ontology concept IRI; no instance sources are required. |
| 7. Completed boards and actual filament | "Which Hydro Tower boards are completed, and what filament did they use?" | Resolve the Project, run project execution status, return only `Satisfied` boards, and report material only from each primary completing Print's `USED_SPOOL`. Explicitly report a missing spool. | Project, part, board, target G-code, completing Print, and recorded spool sources; `REALIZED_BY`, `REQUIRES_BOARD`, `TARGETS`, `SATISFIES_PLAN`, `PRINTED_AS`, and available `USED_SPOOL` evidence. |
| 8. Stable board follow-ups | "Are those completed? Do they have Prints? Which target G-code and successful Print completed each?" | Reuse stable board IDs with the direct/batch board execution tool. Distinguish all attempts from the successful target-matched completing Print. | The referenced board IDs remain present in reply-scoped sources; target, attempt, completion, and optional spool edges remain present in evidence. |
| 9. Project-list follow-up identity | "List every Project." followed by "How many completed boards are associated with the HDRY project?" | Treat a multi-Project source list as an unordered candidate set rather than mapping unlabeled IDs to response ordinals. Resolve the unique Project label/reference, preserve total counts, and serialize only the bounded returned board page. | The resolved Project source, exact aggregate counts, bounded board sources/evidence, and no unrelated Project ID selected from prior list history. |

The complete inputs, routing rules, and observable outcomes are normative in
the [canonical user-story contract](../openspec/changes/add-ontology-grounded-agent/user-stories.md).
The fulfillment-specific conversation is implemented directly in
[`test_fulfillment_query_reports_completed_boards_actual_material_and_evidence`](../tools/print-lineage/tests/test_ontology_agent_uat.py),
[`test_fulfillment_tools_support_the_full_multi_turn_board_flow`](../tools/print-lineage/tests/test_ontology_agent_uat.py),
and
[`test_fulfillment_multi_turn_endpoint_keeps_reply_scoped_evidence`](../tools/print-lineage/tests/test_ontology_agent_uat.py).
Project-list identity and bounded-payload regressions are covered by
[`test_project_reference_disambiguates_and_execution_payload_stays_bounded`](../tools/print-lineage/tests/test_ontology_agent_uat.py)
and
[`test_project_list_history_does_not_poison_followup_identity`](../tools/print-lineage/tests/test_ontology_agent_uat.py).
Its records are defined in
[`seed_ontology_agent_uat`](../tools/print-lineage/tests/fixtures/seed_ontology_agent_uat.py);
the separate
[`seed_ontology_agent_structural_ambiguity`](../tools/print-lineage/tests/fixtures/seed_ontology_agent_uat.py)
keeps invalid graph shape out of the happy-path Project.

## Acceptance flows

### Semantic concept discovery

```mermaid
sequenceDiagram
    actor User
    participant UI as Ask AI UI
    participant Agent as Agent
    participant VKG as Semantic mapping

    User->>UI: What is a planned board?
    UI->>Agent: Send question
    Agent->>VKG: describe_concept(PlannedBoard)
    VKG-->>Agent: Class, runtime mapping, relationships, evidence
    Agent-->>UI: Reply with sources and evidence
    UI-->>User: Render concept evidence
```

This flow reads the mapping contract only. It does not query instance data, so
`sources` can remain empty while ontology and application-schema evidence are
present.

### Data query and planned-execution status

```mermaid
sequenceDiagram
    actor User
    participant Agent as Agent
    participant Resolver as Entity resolver
    participant Query as Fixed semantic query
    participant DB as SQLite graph data

    User->>Agent: Which Hydro Tower boards are incomplete?
    Agent->>Resolver: Resolve Project by exact label or id
    alt One project matches
        Resolver->>DB: Read candidate Project
        DB-->>Resolver: Resolved Project
        Resolver-->>Agent: Project id and source
        Agent->>Query: get_project_execution_status(project_id)
        Query->>DB: Parameterized read of plan and attempts
        DB-->>Query: Parts, boards, targets, prints, edges
        Query-->>Agent: Incomplete boards, sources, typed evidence
        Agent-->>User: Report outstanding targets
    else No or multiple projects match
        Resolver-->>Agent: Absence or disambiguation candidates
        Agent-->>User: Report absence or request a choice
    end
```

The same fixed-handler boundary applies to material lookup and provenance:
the agent supplies typed parameters to an approved handler, never query text.

### Completed boards and actual material

```mermaid
sequenceDiagram
    actor User
    participant Agent as Ontology-grounded agent
    participant ProjectTool as Project execution tool
    participant Query as Fulfillment evaluator
    participant DB as SQLite graph

    User->>Agent: List completed boards and actual filament
    Agent->>ProjectTool: get_project_execution_status(project_id)
    ProjectTool->>Query: Evaluate every PlannedBoard
    Query->>DB: Read TARGETS, SATISFIES_PLAN, PRINTED_AS, USED_SPOOL
    DB-->>Query: Recorded nodes and edges
    Query-->>ProjectTool: Satisfied, Attempted, Unstarted + evidence
    ProjectTool-->>Agent: completed_boards, sources, evidence
    Agent-->>User: Boards, target G-code, completing Print, recorded spool
```

The evaluator does not read material from filenames. A satisfied board with no
`USED_SPOOL` edge remains satisfied, but its actual filament is reported as
unrecorded.

### Stable multi-turn board follow-ups

```mermaid
sequenceDiagram
    actor User
    participant Agent as Ontology-grounded agent
    participant ProjectTool as Project execution tool
    participant BoardTool as Direct/batch board tool

    User->>Agent: Which Hydro Tower boards are completed?
    Agent->>ProjectTool: get_project_execution_status(project_id)
    ProjectTool-->>Agent: Completed board IDs and evidence
    Agent-->>User: Completed board list
    User->>Agent: Are those completed?
    Agent->>BoardTool: get_board_execution_details(board_ids, project_id)
    BoardTool-->>Agent: Per-board fulfillment
    Agent-->>User: Confirm each board
    User->>Agent: Do they have Prints?
    Agent->>BoardTool: get_board_execution_details(same board IDs)
    BoardTool-->>Agent: Attempts and completing Prints
    Agent-->>User: Distinguish attempts from completion
    User->>Agent: Which target G-code and Print completed each?
    Agent->>BoardTool: get_board_execution_details(same board IDs)
    BoardTool-->>Agent: Targets, primary completing Prints, evidence
    Agent-->>User: Grounded target and Print pairs
```

Exact-label board lookup without a Project scope can return
`disambiguation`. The fixture intentionally gives two Projects a board named
`Hydro Tower base board`; Project-scoped lookup resolves only the intended
one.

### UI evidence response

```mermaid
sequenceDiagram
    actor User
    participant UI as Ask AI UI
    participant API as POST agent chat
    participant Agent as Agent
    participant Tool as Read-only semantic tool

    User->>UI: Ask an approved UAT question
    UI->>API: Message and prior history
    API->>Agent: Invoke agent
    Agent->>Tool: Invoke fixed tool parameters
    Tool-->>Agent: Facts, sources, typed evidence
    Agent-->>API: Grounded reply
    API-->>UI: Reply, sources, evidence
    UI-->>User: Render reply-scoped sources and evidence
```

`sources` remains backward compatible. `evidence` is additive and records
ontology facts, application-schema mappings, instance edges, or capability
limits for the reply that used them.

## Expected fulfillment sources and evidence

| Answer fact | Required source nodes | Required edge evidence |
|---|---|---|
| Board belongs to the requested Project | Project, BuildPart, PlannedBoard | `REALIZED_BY`, `REQUIRES_BOARD` |
| Board target | PlannedBoard, GCodeFile | `TARGETS` |
| Attempt association | Print, PlannedBoard | `SATISFIES_PLAN` |
| Actual execution G-code | GCodeFile, Print | `PRINTED_AS` |
| Successful completion | PlannedBoard, target GCodeFile, successful Print | Matching `TARGETS`, `PRINTED_AS`, and `SATISFIES_PLAN` |
| Actual filament | Primary completing Print, FilamentSpool | `USED_SPOOL` |
| Missing actual filament | Completing Print remains a source | Missing-segment marker; no fabricated spool source |

Every board, Print, target G-code, and spool named in an answer must retain its
stable node ID in `sources`. Every asserted relationship must be present in
`evidence`. Reply-scoped evidence must not include a later successful Print's
spool as the primary completion material, a failed attempt's spool, or material
parsed from a filename.

## Running the acceptance evidence

Use the [ontology-agent-uat skill](../.github/skills/ontology-agent-uat/SKILL.md)
from the root of the intended Git worktree. The runner builds a branch-tagged
UAT image and keeps each worktree's image isolated. Run each example below
from that same root so its relative paths resolve in the selected checkout.

### Deterministic UAT

Run the deterministic suite first:

```bash
.github/skills/ontology-agent-uat/run-ontology-agent-uat.sh deterministic
```

Deterministic mode builds and runs only the branch UAT. It uses the seeded
fixture and mocked-agent behavior, accepts no environment file, and makes no
provider call.

The equivalent direct Docker commands, useful when debugging the helper, are:

```bash
docker build --target uat \
  --tag 3dp-tracker-ontology-uat:fulfillment \
  tools/print-lineage
docker run --rm 3dp-tracker-ontology-uat:fulfillment
```

For the full deterministic backend suite required by a release gate, run:

```bash
cd tools/print-lineage
uv run pytest -q
```

### Live provider smoke

The live smoke is opt-in and is not a deterministic acceptance gate. It can
call a configured provider and requires an explicit acknowledgement and an
explicit environment-file path. These examples use the selected checkout's
local, untracked `tools/.env`; use it only if it contains the intended live
provider configuration, or supply the path to another local, untracked env
file explicitly.

```bash
.github/skills/ontology-agent-uat/run-ontology-agent-uat.sh live \
  --acknowledge-live-provider \
  --env-file tools/.env
```

To run deterministic UAT followed by the opt-in configured-provider smoke
in one invocation:

```bash
.github/skills/ontology-agent-uat/run-ontology-agent-uat.sh all \
  --acknowledge-live-provider \
  --env-file tools/.env
```

Only after explicitly opting in and verifying the environment file, use this
direct live-container equivalent if debugging the helper:

```bash
docker run --rm \
  --env-file tools/.env \
  -e RUN_LIVE_AGENT_TESTS=1 \
  3dp-tracker-ontology-uat:fulfillment \
  pytest tests/live/test_ontology_agent_live.py --no-cov -v
```

Both `live` and `all` require `--acknowledge-live-provider`; they must not run from
ambient provider environment variables. The runner verifies that the supplied
file has the required provider configuration before Docker starts, without
including or inspecting secret values. It passes that file only to the live
Docker container at runtime, runs the configured-provider smoke there, and
does not add the file to the image, build arguments, test arguments, output,
or tracked configuration.

If live configuration is absent or invalid, the runner stops before starting
Docker and reports the configuration failure; do not replace the explicit
path with a credential value. If a deterministic or live test fails, its
command exits unsuccessfully and the failure remains acceptance evidence.
A live result never overrides a deterministic failure. Record an unavailable
or failed live smoke as such while retaining the deterministic result.

## Evidence review

For each deterministic result, confirm that the answer and structured payload
match its UAT row, sources identify only returned nodes, and evidence names
the applicable ontology IRI. Confirm that database snapshots are unchanged
after every use case. A live result is supplemental confirmation that tool
selection and reply rendering work with a configured provider; it must not
mask a deterministic failure.
