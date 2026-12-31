# Tasks: Add Planned-Board Fulfillment Semantics

## 0. Start

- [x] 0.1 Check out change and mark as in progress
- [x] 0.2 Confirm implementation uses an isolated `copilot/*` or `feature/*`
  worktree based on current `origin/dev`; record branch and path in
  `effort.md`.
- [x] 0.3 Reproduce the reported completed-board conversation against a
  deterministic fixture and record the incorrect tool route and answer in
  `effort.md`. Commit the regression only after it passes, or temporarily mark
  it `xfail` and remove that marker before stage gate 4.G.

**Stage gate — baseline captured**
- [x] 0.G The approved proposal is checked out in an isolated worktree; the
  failing baseline and tool trace are recorded in `effort.md`; no deliberately
  failing test remains in a green delivery branch.

## 1. Finalize the fulfillment contract

- [x] 1.1 Add `PlanFulfillmentState`, `Unstarted`, `Attempted`, `Satisfied`,
  `hasFulfillmentState`, `completesPlan`, and `completedBy` to the semantic
  contract and ontology design ledger.
- [x] 1.2 Define one target-sensitive completion case matrix covering no
  attempt, failed, partial, mismatched-target, missing-target, and successful
  target-matched attempts; multiple qualifying successes; and ambiguous
  `TARGETS`, `PRINTED_AS`, or `SATISFIES_PLAN` structures.
- [x] 1.3 Specify result shapes for project-wide and board-specific execution
  detail, including counts, state, Print, target/actual G-code, spool evidence,
  `missing_segments`, all qualifying completing Prints,
  `primary_completing_print`, and honest missing-evidence markers.
- [x] 1.4 Review `add-agent-session-memory` compatibility and confirm all new
  facts fit the existing versioned evidence envelope without expanding that
  change's scope or requiring a new `SemanticEvidence.kind`.

**Stage gate — contract reviewable**
- [x] 1.G The reviewed completion case matrix maps every state, valid
  transition, multiple-success case, and structural error to observable graph
  conditions; result fields and evidence sources are explicit; no persisted
  derived state or session change is required.

## 2. Extend and validate the ontology

- [x] 2.1 Add the approved fulfillment classes, individuals, and properties
  to the canonical packaged Turtle ontology; clarify `satisfiesPlan` attempt
  semantics in its label/comment and document the completion invariant.
- [x] 2.2 Advance ontology version and application expectation from `0.3.0`
  to `0.4.0`; update all version-sensitive tests and references; verify no
  stale `0.3.0` expectation remains under `tools/`, `docs/`, or `.github/`.
- [x] 2.3 Extend the ontology-to-application ledger and mappings for the new
  terms and derived fulfillment rule.
- [x] 2.4 Validate RDF kinds, domains/ranges, inverse/subproperty declarations,
  ledger coverage, and deliberate invalid-rule cases.

**Stage gate — ontology expresses plan fulfillment**
- [x] 2.G Standalone ontology validation and semantic mapping validation pass;
  `PlannedBoard` can expose a plan-specific fulfillment state; the
  `satisfiesPlan` label/comment explicitly describes attempt association; only
  successful target-matched attempts produce `completesPlan`; package and
  Docker resources report ontology version `0.4.0`.

## 3. Unify board fulfillment queries

- [x] 3.1 Enumerate every completion consumer, including agent queries, API
  build-plan summaries, and burndown calculations; extract or reuse one typed
  evaluator for all consumers.
- [x] 3.2 Enrich project execution results with explicit completed/incomplete
  collections, fulfillment-state counts, target and actual G-code, successful
  Print, and completing-Print spool evidence.
- [x] 3.3 Add a fixed read-only board execution-detail helper with ID/exact
  label resolution, optional Project scope, batch board-ID input, and
  ambiguity handling.
- [x] 3.4 Ensure actual material is returned only from `USED_SPOOL` edges on
  the completing Print; expose missing material evidence without fallback.
- [x] 3.5 Add direct query tests for every completion case, duplicate labels,
  repeated boards targeting one G-code, multiple qualifying successes,
  structural ambiguity, multiple attempts, multiple spools, and missing spool
  evidence.

**Stage gate — one authoritative result**
- [x] 3.G A named parity test proves agent, API summary, and burndown consumers
  return identical fulfillment decisions; `Satisfied + Attempted + Unstarted`
  counts equal total boards and `incomplete = Attempted + Unstarted`; evidence
  identifies the exact Print and G-code path; no filename is used as
  actual-material evidence.

## 4. Correct agent routing and follow-up grounding

- [x] 4.1 Add or update read-only agent tools for filtered project execution
  status and direct board execution detail.
- [x] 4.2 Update generated semantic context and routing instructions to
  distinguish Project status, plan fulfillment, Print result, and physical
  artifacts.
- [x] 4.3 Route completed/printed/outstanding board questions through execution
  tools and prohibit broad search or Project status as completion authority.
- [x] 4.4 Preserve stable project and board IDs in tool results so follow-up
  references can be resolved from supplied conversation history; if history
  lacks resolvable IDs, rerun project execution status or disambiguate.
- [x] 4.5 Add mocked-agent tool-trace tests proving the initial question and
  follow-ups use the approved tools and do not fabricate absence or material.

**Stage gate — conversation remains grounded**
- [x] 4.G The deterministic multi-turn trace correctly identifies completed
  boards, their completing Prints, target G-code, and actual spool evidence;
  follow-ups reuse the same entities; assertions verify every board and Print
  ID named in the answer appears in `sources` with its relationship facts in
  `evidence`.

## 5. Expand use-case documentation and UAT

- [x] 5.1 Add the completed-board scenario to the reusable UAT fixture with
  successful, failed/partial, mismatched-target, missing-spool, and misleading
  filename-material cases.
- [x] 5.2 Add direct semantic-query, tool, mocked-agent, endpoint, and evidence
  assertions for the full multi-turn acceptance flow.
- [x] 5.3 Update `docs/ontology-grounded-agent-uat.md` with the plan-fulfillment
  invariant, use-case descriptions, Project-versus-board distinction,
  renderable sequence diagrams, expected evidence, and links to source UAT
  data/tests.
- [x] 5.4 Update the repository ontology-agent UAT skill only if command,
  selector, expected-output, or triage instructions change.
- [x] 5.5 Run the branch-built deterministic ontology-agent UAT and the
  explicitly authorized live-provider smoke separately; record both outcomes
  without exposing credentials.

**Stage gate — documented regression coverage**
- [x] 5.G The UAT guide lets a contributor trace each expected answer to its
  fixture and test; deterministic Docker UAT passes the new scenario; live
  smoke separately confirms the model follows the intended tool path and
  evidence contract.

## 6. Validate and deliver

- [x] 6.1 Run focused Ruff, backend tests/coverage, ontology validation,
  package-resource tests, and affected frontend checks if response rendering
  changes.
- [x] 6.2 Run
  `openspec validate add-planned-board-fulfillment --strict --no-interactive`
  and update task completion plus effort actuals.
- [x] 6.3 Commit with the required co-author trailer, push the isolated branch,
  and open a PR targeting `dev` with stage-gate and regression evidence.
- [x] 6.4 Confirm the PR does not implement session persistence or introduce
  stored fulfillment state, arbitrary query execution, or filename-derived
  material claims.

**Stage gate — review handoff complete**
- [x] 6.G All scoped checks pass; the PR targets `dev`; its description links
  the proposal, ontology version change, documented use case, deterministic
  UAT, live smoke outcome, and explicit non-goals.
