# Tasks: Add Ontology-Grounded Lineage Agent

## 0. Start

- [x] 0.1 Check out change and mark as in progress

**Stage gate — implementation environment**
- [x] 0.G Confirm work occurs in an isolated `copilot/*` or `feature/*`
  worktree based on `origin/dev`; record the branch and worktree path in
  `effort.md`.

## 1. Finalize semantic contract

- [x] 1.1 Record canonical ontology resource path; pin expected ontology IRI
  `https://schemas.3dp-tracker.dev/ontology/printing-process` and target
  version `0.3.0`; record package-data ownership and RDFLib dependency version
  in code and design documentation.
- [x] 1.2 Add ontology state `:Planned` and define project-status and
  print-result value normalizations.
- [x] 1.3 Define the explicit ontology-to-application storage mapping:
  ontology classes to runtime `NodeType` values and Pydantic metadata paths,
  ontology properties to endpoint-qualified `EdgeType` identities, and
  ontology states to stored values. Include the complete local-term ledger
  (`mapped`, `intentionally_future`, or `unsupported`).
- [x] 1.4 Define endpoint-qualified object-property identity
  `(EdgeType, from_node_type, to_node_type)`, including both `PART_OF`
  meanings and their traversal behavior.
- [x] 1.5 Define the additive `ChatResponse.evidence` model and the
  session-memory handoff envelope while preserving `sources`.
- [x] 1.6 Review and approve the user-story query contracts and sequence
  diagrams that specify routing, tools, database boundaries, evidence, and
  measurable outcomes.

**Stage gate — contract complete**
- [x] 1.G Reviewable contract names every supported concept, query capability,
  its application storage location, state normalization, evidence field, and
  out-of-scope future term; all `PART_OF` mappings are unambiguous; each
  approved target question has an accepted user-story contract and sequence
  flow.

## 2. Package and validate the ontology source

- [x] 2.1 Relocate the Turtle file into `lineage` package data, remove the
  duplicate docs source, and update documentation, validator commands, skills,
  and links.
- [x] 2.2 Add and lock the application RDFLib dependency; configure setuptools
  package-data inclusion.
- [x] 2.3 Implement ontology resource loading and expected IRI/version checks
  with explicit agent-initialization failure handling.
- [x] 2.4 Add resource/package tests and Docker-image coverage proving the
  canonical Turtle file is available at runtime.

**Stage gate — ontology is deployable**
- [x] 2.G The standalone validator, installed application package, and Docker
  image each parse the same packaged ontology resource successfully; no
  `docs/` duplicate or stale reference remains.

## 3. Validate and activate the semantic mapping layer

- [x] 3.1 Activate the phase-1 mapping declarations with covered runtime
  validation and semantic-context generation; keep `agent.py` as thin wiring.
- [x] 3.2 Validate mapped IRIs and RDF kinds, ledger completeness, runtime
  `NodeType`/`EdgeType` values, endpoint-qualified edge directions, Pydantic
  metadata paths, and normalized state values before agent initialization.
- [x] 3.3 Generate a concise semantic prompt context from the mapping rather
  than a handwritten edge block.
- [x] 3.4 Add unit tests for valid mappings and each intentional validation
  failure class.

**Stage gate — semantic model is trustworthy**
- [x] 3.G Tests prove all local terms are accounted for, mappings cannot
  conflate the two `PART_OF` relationships, and a deliberate ontology/model
  drift fails clearly before agent use.

## 4. Add safe ontology-guided queries and tools

- [x] 4.1 Implement a read-only entity resolver that returns a unique typed
  node, no match, or disambiguation candidates; it MUST NOT silently select an
  ambiguous node.
- [x] 4.2 Implement parameterized read helpers for material/brand print lookup,
  planned-board execution status, and print provenance; preserve existing
  result-sensitive board-completion rules.
- [x] 4.3 Add read-only agent tools for concept discovery, relationship-path
  explanation, semantic lookup, plan-vs-execution status, provenance trace,
  and future/unsupported concept explanation.
- [x] 4.4 Return source nodes and typed ontology/data-edge evidence from tools;
  reject unsupported requests without dynamic SQL or SPARQL.
- [x] 4.5 Add direct tool tests for entity resolution, direction, filters,
  empty results,
  evidence shape, ambiguity disambiguation, and absence of mutations.

**Stage gate — UAT data access is safe and complete**
- [x] 4.G Each six approved UAT question reaches only approved parameterized
  handlers, returns evidence for available facts, and explicitly states absent
  or future-only data without mutating the database; ambiguous entity names
  require user disambiguation rather than silent selection.

## 5. Integrate the agent, API, and chat UI

- [x] 5.1 Replace the handwritten agent edge context with generated semantic
  context and tool-selection guidance that distinguishes ontology facts from
  instance facts.
- [x] 5.2 Extend API request/result parsing and response models with additive
  typed `evidence`, retaining existing `sources` behavior and error handling.
- [x] 5.3 Update frontend API types and Ask AI replies to render per-message
  node sources and collapsible edge/path evidence.
- [x] 5.4 Document the evidence-envelope dependency for
  `add-agent-session-memory` without implementing session persistence here.

**Stage gate — compatibility and UX**
- [x] 5.G Existing node-source clients continue to work unchanged, while an
  agent response with semantic evidence renders each edge/path explanation in
  the chat UI and associates it with the correct reply.

## 6. Verify the acceptance suite

- [x] 6.1 Add deterministic fixture and mocked-agent tests for all six approved
  target questions: concept discovery, relationship explanation, semantic
  lookup, plan-versus-execution, provenance trace, and future-concept limits.
- [x] 6.2 Add endpoint, frontend, package-resource, and container tests for
  sources/evidence compatibility and failure behavior.
- [x] 6.3 Run focused formatting, lint, type/test, ontology-validation, and
  Docker checks; run an opt-in live-model smoke test separately when
  credentials are available.
- [x] 6.4 Run `openspec validate add-ontology-grounded-agent --strict
  --no-interactive` and update task completion plus effort actuals.
- [x] 6.5 Publish repository UAT documentation that links the accepted
  use-case descriptions, renderable sequence diagrams, canonical user-story
  contract, deterministic fixture/tests, and credential-gated live-model
  smoke test source.

**Stage gate — release candidate**
- [x] 6.G All deterministic checks pass, the strict OpenSpec validation passes,
  the six target questions meet their observable expectations, the repository
  UAT guide links the source scenarios and tests, and any credential-gated
  smoke result is recorded without masking deterministic failures.

## 7. Run branch-built UAT

- [x] 7.1 Add a named Docker `uat` target that installs locked development
  dependencies, application package, packaged ontology, and UAT test tree from
  the current worktree without source bind mounts.
- [x] 7.2 Add a repository ontology-agent UAT skill and executable helper for
  branch-image builds, deterministic UAT, required live UAT, diagnostics, and
  targeted cleanup.
- [x] 7.3 Require an explicit `--env-file` and live acknowledgement; preflight
  supported provider, model, and matching credential presence without
  printing, sourcing, image-baking, or committing secret values.
- [x] 7.4 Add focused runner/preflight coverage, build the UAT target, run all
  deterministic UAT questions in the built image, and run the configured
  real-provider smoke in a separate disposable container.
- [x] 7.5 Update the repository UAT guide with the skill, deterministic and
  live invocation commands, canonical artifact links, and separate result
  reporting.

**Stage gate — branch-built UAT complete**
- [x] 7.G The branch-built deterministic UAT suite passes; the required
  explicitly configured live-provider smoke passes; no credential is present
  in image build arguments, image configuration, source control, or command
  output; and the UAT guide links the reproducible skill workflow.

## 8. Deliver through review

- [x] 8.1 Commit the approved implementation with the required co-author
  trailer on the isolated worktree branch.
- [x] 8.2 Push the branch and open a PR targeting `dev`; include all stage-gate
  evidence and the `add-agent-session-memory` sequencing note.
- [x] 8.3 Update `effort.md` with actuals, variance, and delivery links.

**Stage gate — handoff complete**
- [x] 8.G A PR to `dev` exists from the isolated branch, links the validated
  proposal and test evidence, and makes no unapproved session-memory change.
