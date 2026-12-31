# Change: Add Planned-Board Fulfillment Semantics

## Why

The application already derives planned-board completion from concrete graph
evidence: a successful `Print` must be linked to the `PlannedBoard` and must
have been produced from that board's target `GCodeFile`. The canonical ontology
does not represent that derived plan-fulfillment state explicitly, however,
and its generic `hasState` property does not apply to `PlanArtifact`.

This gap contributed to an observed agent failure. The agent confused a
completed `Project` with completed `PlannedBoard` entries, treated G-code
filename text as material evidence, and later claimed that the boards had no
associated Prints even though the database contained successful matching
Prints and `USED_SPOOL` relationships. The existing project execution tool
could derive the correct answer, but its contract emphasizes incomplete boards
and does not provide board-scoped material evidence or reliable follow-up
routing.

## What Changes

- Add explicit ontology semantics for plan fulfillment:
  `PlanFulfillmentState`, `Unstarted`, `Attempted`, `Satisfied`,
  `hasFulfillmentState`, `completesPlan`, and its inverse `completedBy`.
- Preserve the stored `SATISFIES_PLAN` edge as evidence that a Print is
  evaluated against a PlannedBoard. Treat `completesPlan` as a derived
  relationship that exists only when the linked Print succeeded and its
  actual G-code is the board's target G-code.
- Extend the typed semantic contract with a covered, deterministic
  planned-board fulfillment rule. Do not persist derived fulfillment state or
  add an RDF instance store.
- Expand board execution query results to expose explicit completed and
  incomplete collections, fulfillment counts and state, successful Print,
  target and actual G-code evidence, and `USED_SPOOL` material evidence.
- Add a direct planned-board execution-detail query for board-specific and
  conversational follow-up questions.
- Strengthen agent routing so questions about completed, printed, attempted,
  or outstanding boards use board execution tools rather than Project status,
  filename interpretation, or broad lineage search.
- Add deterministic multi-turn regression UAT based on the observed failure,
  including completion, associated Print, target G-code, and consumed-spool
  follow-ups.
- Update the ontology-agent use-case documentation with the completion
  invariant, distinctions between Project status and plan fulfillment,
  sequence diagrams, evidence expectations, and links to the UAT source.

## Impact

- **Affected specs:** `print-lineage`
- **Affected ontology:** packaged printing-process ontology; expected version
  advances from `0.3.0` to `0.4.0`
- **Affected backend:** semantic contract and validation, semantic query
  models/helpers, agent tools and routing prompt, ontology UAT fixtures/tests
- **Affected documentation:** `docs/ontology-grounded-agent-uat.md` and its
  linked use-case/sequence material
- **Compatibility:** no database migration, no stored edge rename, no
  arbitrary SQL/SPARQL, and no change to the versioned chat evidence envelope
  shape. Existing node and edge identifiers remain authoritative.
- **Related active change:** `add-agent-session-memory` remains separate. It
  may persist the additional evidence facts through the existing
  `SessionEvidenceEnvelope`; this change does not implement session storage.
- **Related active change:** `update-project-build-plan-ux` relies on the same
  planned-board completion invariant for summaries and burndown. This change
  centralizes that invariant without changing the UX proposal's requirements.
  Because that change adds requirements rather than modifying the ontology
  requirements changed here, either proposal may be archived first after both
  implementations preserve evaluator parity.

## Scope Boundaries

- A `PlannedBoard` remains a plan record, not a physical printed artifact.
- A successful `Print` remains the execution record; this change does not add
  a new physical plate/board node type.
- Fulfillment is derived at query time from authoritative graph facts and is
  not stored as mutable board metadata.
- The change does not introduce OWL reasoning, SHACL execution, a graph
  database, an RDF instance store, or LLM-authored query text.
- The change does not infer consumed material from filenames, slicer labels,
  or target G-code metadata when `USED_SPOOL` evidence is absent.
- The change does not add persistent conversational memory.

## Rubber-Duck Review Outcomes

An alternate-model review confirmed the plan/execute/artifact separation and
the compatibility of the existing evidence envelope. The proposal was
strengthened to make these implementation hazards explicit:

- structural ambiguity is an error, never a fulfillment state;
- multiple qualifying Prints retain all completion evidence plus a
  deterministic primary completing Print;
- agent, API build-plan summary, and burndown consumers must share one
  evaluator and parity test;
- duplicate-label and unresolved-history follow-ups require scoped resolution
  or disambiguation;
- completion-material evidence comes only from the primary completing Print's
  `USED_SPOOL` edges; and
- UAT includes a misleading filename-material case that must not override
  recorded spool evidence.

## Delivery

Implementation MUST occur in an isolated `copilot/*` or `feature/*` worktree,
be pushed to the remote, and be delivered through a pull request targeting
`dev`. Proposal approval is required before implementation starts.
