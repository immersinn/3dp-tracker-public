# Worked Example (it.3)

`semantic-evidence.ttl` hand-traces the print-lineage requirement
**Semantic Evidence for Agent Replies** (from the archived
`add-ontology-grounded-agent` change) through scenarios, tests, code units,
a sequence diagram, actors/goals, and change history. A second short
fragment shows a domain-ontology link. Every block is labeled
`[authored]` or `[derived]` to test the D4 split.

The goal was to test the model and `identifiers.md` on real repo content
before writing any tooling.

## Checks run

```bash
uv run python scripts/validate_turtle.py \
  openspec/changes/add-appgraph-foundation/examples/semantic-evidence.ttl
# VALID …
```

Three ad-hoc SPARQL queries were run with RDFLib against the example
(the queries were throwaway; the results are what matter):

| Query | Result |
| --- | --- |
| **Trace** requirement → scenarios → tests | Both scenarios found. Scenario 1: an integration test and a UAT test verify it. Scenario 2: one UI unit test verifies it, another only exercises it. |
| **Impact** of changing Python `SemanticEvidence` | Reached `agent_chat` (Python) and `EvidenceList` (UI), the tests covering them, both scenarios, and both goals. The UI was reached **only** because of the authored `mirrors` link (F4). |
| **Gaps** (scenarios with no `verifies`) | Correctly flagged the second fragment's scenario, which was left untagged on purpose. |

## Findings

| # | Finding | Consequence for the design |
| --- | --- | --- |
| F1 | The ID scheme worked on every artifact type with no collisions. Tags run to about 100 characters. Python tests already ignore `E501`, and Prettier does not wrap comments, so this is fine **in tests**. | Keep the scheme. Long IDs are another reason not to put tags in production code (see F8). |
| F2 | The main requirement is about the app's own agent, not the printing domain, so it has **no natural domain link**. The planned-board requirement links cleanly to `pp:PlannedBoard`, `pp:Print`, `pp:Planned`, and `pp:Completed`. | `ag:aboutConcept` is optional. SHACL must not require it. |
| F3 | Diagram participants bind to different kinds of things: an actor (User), a component (UI, Tool), and a code unit (API). | `ag:bindsTo` needs a union range (Actor ∪ Component ∪ CodeUnit). |
| F4 | The Python `SemanticEvidence` model and the TypeScript `SemanticEvidence` type are one contract in two languages. No static extractor can see that link, but impact analysis is wrong without it. This repo has many such API types. | Add authored `ag:mirrors` links. Later, an extractor could match FastAPI response models to `client.ts` types by name. |
| F5 | Test → code `covers` links from static imports are weak. The UAT and API tests reach the code over HTTP through a test client and never import `agent_chat`, so impact analysis misses them. | New option **D14**: use per-test coverage data (`pytest-cov --cov-context=test`, vitest coverage) as an optional derived source for `covers`. |
| F6 | Turtle prefixed names cannot contain an unescaped `/`, so `app:req/x/y` is invalid. | Authored files use `@base` with relative IRIs (`<req/…>`). Generated files are unaffected. Add this to an authoring style guide. |
| F7 | Mermaid messages only have position numbers as IDs. Authored `depicts` links on `msg/14` break when someone edits the diagram. | Put diagram links **inside the diagram** as Mermaid comments, the same pattern as test tags. For example: `%% appgraph: depicts print-lineage/…#…` on the line above a message, and `%% appgraph: bind UI component:ask-ai-ui`. Phase 2 detail. |
| F8 | **Q8 answer:** the requirement → code link came out of scenario → test → `covers` without any `implements` tags. The gaps came from cross-language contracts (F4) and HTTP-level tests (F5), which `implements` tags would not fix. | **D12 → proposed: no `implements` tags in production code.** Revisit if coverage-based `covers` (D14) proves noisy. |
| F9 | The best sequence diagram for this requirement lives in an **archived** change's `design.md`, not next to the current spec. Archived diagrams can drift from the code. | New question **Q10**: where do *current* diagrams live? Options: `openspec/specs/<cap>/design.md`, or keep them in archive and flag them as historical. |
| F10 | Actors and goals were quick to write and made impact output more meaningful ("affects: *Understand why the agent gave an answer*"). The risk is a pile of vague goals. | Keep goals few per capability. The formalize-an-ask skill should reuse existing goals before creating new ones. |
| F11 | Components (`ask-ai-ui`, `semantic-tools`) are repo-specific groupings that no extractor produces. | Components are authored repo content under `appgraph/`, which matches D1. |
| F12 | Between writing this example (2026-10-24) and rebasing onto `dev` the same day, PRs #37–#39 moved the requirement from line 1362 to 1433 and the tests by hundreds of lines. Every `#L` reference in the example had to be updated by hand. | Line numbers belong only in **derived** facts, which are rebuilt every time. Authored facts must point at IDs, never lines. This supports D4 and the inline-tag approach. |

## Draft vocabulary used

These terms were invented for the example. They feed task 0.5 (term list)
and the vocabulary evaluation in task 0.3.

- **Classes:** `Capability`, `Requirement`, `Scenario`, `Change`, `Actor`,
  `Goal`, `Test`, `SourceFile`, `CodeUnit`, `Component`, `SequenceDiagram`,
  `Participant`, `Message`
- **Properties:** `partOf`, `hasScenario`, `status`, `introducedBy`,
  `serves`, `heldBy`, `verifies`, `exercises`, `covers`, `testKind`,
  `definedIn`, `symbolKind`, `dependsOn`, `mirrors`, `hasParticipant`,
  `from`, `to`, `order`, `bindsTo`, `depicts`, `aboutConcept`, `source`,
  `alias`, `archivedOn`
