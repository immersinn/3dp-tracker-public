## Context

STUB — see `source-prompt.md` and `notes.md` for background. This repo
already has: a packaged Turtle ontology (`printing-process.ttl`, PROV-O
based, two-layer), RDFLib, an ontology-validation skill, OpenSpec specs with
stable Requirement/Scenario headings, and Mermaid diagrams in design docs.

## Goals / Non-Goals

- Goals: see `proposal.md`. Primary consumer is coding agents.
- Non-Goals: see `proposal.md`.

## Architecture Sketch (draft)

```mermaid
flowchart LR
  subgraph Sources["Repository sources"]
    OS[OpenSpec specs/changes]
    SRC[Python / TS source]
    TST[Tests + trace annotations]
    DIA[Mermaid diagrams]
    GIT[Git / GitHub - later]
  end
  subgraph Ont["Ontologies"]
    SDLC[App-engineering ontology - generic]
    DOM[Project domain ontology - printing-process.ttl]
  end
  AUTH[Authored graph - committed Turtle]
  EXT[Extractors] --> DER[Derived graph - rebuilt]
  Sources --> EXT
  AUTH --> G[(Merged AppGraph)]
  DER --> G
  Ont --> G
  G --> SH[SHACL validation]
  G --> Q[Named SPARQL queries: trace / impact]
  Q --> CLI[appgraph CLI]
  SH --> CLI
  CLI --> AG[Agents via skills / hooks]
  AG -- proposes Turtle patch --> AUTH
```

## Core / Repo Boundary (accepted, it.2)

AppGraph is built as portable components that live in this repository but
could be copied into another repository unchanged. Anything specific to
3dp-tracker lives outside the core.

| Location | Contents | Portable? |
| --- | --- | --- |
| `tools/appgraph/` | uv package: SDLC ontology, core SHACL shapes, extractor plugin interface, generic extractors (OpenSpec, Python, TypeScript, pytest, vitest, Mermaid, later git/GitHub), named queries, CLI, generic skill sources | Yes |
| `appgraph/` (repo root) | `appgraph.toml` config, authored Turtle, domain-ontology binding (points at `printing-process.ttl`), repo-specific shapes/queries, any repo-specific extractors | No |
| `.claude/skills/`, `.github/skills/` | Installed copies of generic skills + repo-only skills | Mixed |
| `AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md` | Short pointers to AppGraph skills and the test-tag rule | No |

Portability rules (draft):

- The core MUST NOT import from, or contain paths, IRIs, or terms from,
  `print-lineage`, `printing-process.ttl`, or this repo's layout. Everything
  repo-specific comes in through `appgraph.toml`.
- The core's tests run against a small fixture repository inside
  `tools/appgraph/tests/`, not against 3dp-tracker.
- A check (test or CI step) fails if the core references repo-specific names.
- The core may later become its own repository or package with no code changes.

## Trace Annotation Convention (accepted direction, details open)

Trace links come from two places and end up in one place, the KG:

1. **Inline tags (preferred).** When an agent or developer creates a test, it
   adds a language-neutral comment tag next to the test:

   ```python
   # appgraph: verifies print-lineage/print-log-editing#edit-saves-changes
   def test_edit_saves_changes(): ...
   ```

   ```ts
   // appgraph: verifies print-lineage/lineage-graph-layout#nodes-do-not-overlap
   it("lays out nodes without overlap", ...)
   ```

   The test extractor turns each tag into an explicit derived fact
   (`<test> appgraph:verifies <scenario>`), with the file and line as
   provenance. Comments work in any language; a pytest marker may be added
   later as an optional alias.
2. **Authored Turtle.** Used only for links that have no code location
   (manual UAT checklists, external tests).

Validation: a tag that points at a scenario that does not exist is an error;
a scenario with no `verifies` link is reported as a gap.

Agent behavior: a new **test-authoring skill** plus a rule in
`AGENTS.md` / `CLAUDE.md` / `.github/copilot-instructions.md` tells agents to
look up the scenario ID (`appgraph trace` / `query`) and add the tag whenever
they create or substantially rewrite a test.

Open details: exact tag grammar, multiple targets per tag, `exercises`
(weaker than `verifies`) for integration tests, tag placement rules.

## Layered Model (draft)

1. **SDLC layer** (`appgraph:`) — generic classes and properties.
   Candidate core classes: `Actor`, `Goal`, `Requirement`, `Scenario`,
   `Change` (OpenSpec change), `Capability`, `DesignDecision`, `Diagram`,
   `Participant`, `Interaction`, `Component`, `CodeUnit`
   (module/class/function), `Test` (unit/integration/system), `UAT`,
   `TestRun`, `Repository`, `Branch`, `Commit`, `PullRequest`, `Issue`,
   `Environment`, `Deployment`.
   Candidate core properties: `serves`, `heldBy`, `hasScenario`,
   `verifies` / `exercises` (test → scenario),
   `implementedBy`, `realizes`, `depicts`, `bindsTo`, `dependsOn`
   (transitive), `partOf` (transitive), `introducedBy`, `modifiedBy`,
   `deployedTo`, `aboutConcept` (→ domain layer).
2. **Domain layer** — the project's own ontology, imported, unmodified.
   SDLC artifacts link to domain terms via `aboutConcept`.
3. **Instance layer** — authored + derived facts for this repository.

## Decisions

Status key: **Open** (not discussed) · **Proposed** (recommendation, needs
confirmation) · **Accepted**.

| ID | Decision | Status | Current recommendation |
| --- | --- | --- | --- |
| D1 | Package location / portability | Accepted (it.2) | Portable core under `tools/appgraph/` with zero references to this repo; all repo-specific content under root `appgraph/`. See **Core / Repo Boundary**. |
| D2 | Vocabulary reuse | Open | PROV-O (already used) as upper structure; time-boxed evaluation of OSLC RM/QM/CM and DOAP; mint `appgraph:` terms only for gaps. |
| D3 | Domain-ontology binding | Open | Import domain ontology by IRI from config; `appgraph:aboutConcept` with no domain-side changes. |
| D4 | Authored vs. derived storage | Proposed | Authored Turtle committed under `appgraph/authored/` (one file per artifact area for merge-friendliness); derived graph built to a gitignored cache; CI rebuilds and validates. |
| D5 | Where trace links live | Accepted (it.2) | **Both.** Inline `appgraph:` tags written in tests when the test is created (new test-authoring skill + agent instructions); the extractor turns tags into explicit KG facts. Authored Turtle only for links with no code location (e.g. manual UAT). See **Trace Annotation Convention**. |
| D6 | Reasoning scope | Proposed | SHACL (pyshacl, dev-only) + named SPARQL queries + transitive closure on selected properties. No OWL reasoner in MVP. |
| D7 | Agent interface | Accepted (it.2) | CLI (`build`, `validate`, `trace`, `impact`, `query --named`) with JSON output, wrapped by skills for **Claude Code and GitHub Copilot**. MCP is too heavy for the first pass; revisit after Phase 1. |
| D8 | Agent write path | Open | Agent emits Turtle patch → `appgraph validate` → lands via normal PR. No direct writes to derived graph. |
| D9 | IRI scheme + tag grammar | Proposed (it.3) | See `identifiers.md`. Scenario ID `capability/requirement-slug#scenario-slug`, the same before and after archive; renames handled through OpenSpec `RENAMED` aliases. |
| D11 | Skill distribution | Open | Canonical generic skill sources ship in the core (`tools/appgraph/skills/`); a sync command or check keeps the `.claude/skills/` and `.github/skills/` copies identical. Repo-only skills live only in those two directories. |
| D12 | Implementation-side tags | Proposed (it.3) | **No** `implements` tags in production code. The worked example got requirement → code through scenario → test → `covers` (examples F8). |
| D14 | Test → code `covers` source | Open | Static imports/calls by default; optional per-test coverage contexts (pytest-cov, vitest) for HTTP-level and UAT tests (examples F5). |
| D15 | Cross-language contracts | Open | Authored `ag:mirrors` links (Python model ↔ TS type); later, an extractor that matches FastAPI response models to `client.ts` types (examples F4). |
| D16 | Authored links on diagrams | Open | `%% appgraph: …` Mermaid comments inside the diagram rather than links to message numbers (examples F7). Phase 2. |
| D13 | User stories | Proposed (it.3) | No `UserStory` class. Model **who** and **why** as `ag:Actor` and `ag:Goal` linked to requirements (`ag:serves`). `user-stories.md` is an optional extractor input. See `notes.md`. |
| D10 | Human-navigable views | Open | Generated Markdown/Mermaid trace reports first; react-flow UI later. |

## Sequence Diagrams (stubs)

### Agent turns a user ask into graph facts (D7/D8)

```mermaid
sequenceDiagram
  actor Dev
  participant Agent
  participant CLI as appgraph CLI
  participant Repo as authored Turtle
  Dev->>Agent: "Add story: log a failed print with reason"
  Agent->>CLI: query --named related-requirements "failed print"
  CLI-->>Agent: matching requirements + scenarios
  Agent->>Agent: draft UserStory + refines links (Turtle patch)
  Agent->>CLI: validate --patch story.ttl
  CLI-->>Agent: SHACL report (pass / violations)
  Agent->>Repo: write patch (via PR)
  Agent-->>Dev: summary + sequence diagram of the story
```

### Impact analysis for a code change (STUB)

```mermaid
sequenceDiagram
  participant Hook as CI / agent hook
  participant CLI as appgraph CLI
  Hook->>CLI: impact --files <changed paths>
  CLI-->>Hook: affected code units → tests → scenarios → requirements
```

## Risks / Trade-offs (draft)

- Graph staleness if derived facts are not rebuilt automatically → CI gate.
- Annotation burden on developers/agents → skills generate annotations;
  SHACL reports gaps rather than blocking initially.
- Over-modeling before value is proven → MVP limited to traceability.

## Open Questions

See `notes.md` → Open Questions.
