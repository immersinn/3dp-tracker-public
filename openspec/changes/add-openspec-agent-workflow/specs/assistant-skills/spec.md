## ADDED Requirements

### Requirement: Scoped Frontend and Backend Instruction Files
The repository SHALL provide two path-scoped instruction files under
`.github/instructions/` using the CLI's documented `applyTo` frontmatter
scoping: one covering `tools/print-lineage/**` (backend) and one covering
`tools/print-lineage-ui/**` (frontend). The two files' `applyTo` globs SHALL
NOT overlap, so no single file path is scoped by both files at once.
Repository-wide conventions SHALL remain in the existing top-level
instruction files (`AGENTS.md`, `CLAUDE.md`,
`.github/copilot-instructions.md`) rather than being duplicated into the new
scoped files.

#### Scenario: Backend-only edit loads only backend instructions
- **WHEN** an assistant session edits a file under `tools/print-lineage/**`
- **THEN** the backend instruction file's `applyTo` glob matches that path and
  the frontend instruction file's `applyTo` glob does not match it

#### Scenario: Frontend-only edit loads only frontend instructions
- **WHEN** an assistant session edits a file under `tools/print-lineage-ui/**`
- **THEN** the frontend instruction file's `applyTo` glob matches that path and
  the backend instruction file's `applyTo` glob does not match it

#### Scenario: No path matches both scoped instruction files
- **WHEN** the two instruction files' `applyTo` glob patterns are evaluated
  against the full repository file tree
- **THEN** no file path matches both patterns simultaneously

### Requirement: Planning-Only OpenSpec Agent
The repository SHALL provide a custom, runtime-loadable planning agent
definition that composes the existing `requirements-intake`,
`openspec-explore`, `example-extraction`, and `openspec-create` skills into a
single guided workflow, adds explicit diagram, data-model, documentation-plan,
and test-plan checks appropriate to the change being planned, runs a
`rubber-duck` review pass before presenting the proposal for approval, and
records explicit defer/non-goal decisions for any descoped work. The planning
agent SHALL be restricted to creating or editing files under `openspec/**`
and SHALL NOT edit product source under `tools/print-lineage/**` or
`tools/print-lineage-ui/**`, run product builds/tests as an implementation
step, create a git worktree, push a branch, or open a pull request.

#### Scenario: Planning agent produces a complete proposal package
- **WHEN** the planning agent is used to shape a new change from a rough
  request
- **THEN** it produces `proposal.md`, `tasks.md`, `effort.md`, a delta spec
  under `specs/<capability>/`, and (when the change is cross-cutting or
  high-risk) `design.md`, with explicit non-goals and defer decisions recorded
  in `proposal.md`

#### Scenario: Planning agent runs required pre-handoff checks
- **WHEN** the planning agent finishes drafting a proposal package
- **THEN** it records the outcome of diagram, data-model, documentation-plan,
  and test-plan checks for that change, and runs a `rubber-duck` review pass
  before presenting the package as ready for approval

#### Scenario: Planning agent refuses implementation actions
- **WHEN** the planning agent is asked to edit product source, run a build,
  create a worktree, or open a pull request
- **THEN** it declines the action and states that implementation is out of
  its scope, deferring to the implementation agent instead

### Requirement: Implementation OpenSpec Agent
The repository SHALL provide a custom, runtime-loadable implementation agent
definition that consumes an approved OpenSpec change's proposal package,
enforces the repository's mandatory isolated-worktree workflow
(`git worktree` on a `copilot/*` or `feature/*` branch from `origin/dev`)
before any code change, implements the approved scope with accompanying
tests and documentation updates, invokes a review checkpoint (`rubber-duck`
and/or a `code-review` agent) at least once per completed non-trivial
top-level `tasks.md` section in addition to a final pre-handoff review, and
hands off exclusively by pushing the branch and opening or updating a pull
request targeting `dev`. The implementation agent SHALL NOT commit or push
directly to local `dev` or `main`.

#### Scenario: Implementation agent requires a worktree before editing
- **WHEN** the implementation agent begins work on an approved change and no
  matching `copilot/<change-id>` or `feature/<change-id>` worktree/branch
  exists yet
- **THEN** it creates the worktree and branch from `origin/dev` before making
  any file edit

#### Scenario: Implementation agent runs a mid-change review checkpoint
- **WHEN** the implementation agent completes a top-level `tasks.md` section
  with non-trivial risk
- **THEN** it invokes a review checkpoint for that section's changes before
  proceeding to the next section, rather than deferring all review to the end
  of the change

#### Scenario: Implementation agent hands off only via push and PR
- **WHEN** the implementation agent completes and validates its assigned
  scope
- **THEN** it pushes the branch and opens (or updates) a pull request
  targeting `dev`, and does not commit or push directly to `dev` or `main`

### Requirement: Planner-to-Implementer Handoff Contract and Fixture Validation
The repository's planning agent SHALL produce, and the implementation agent
SHALL require as input, a handoff artifact (a `handoff.md` file or an
equivalently named section within the change directory) containing at
minimum: the approved scope summary and non-goals/defer list, the recorded
diagram/data-model/documentation/test-plan check outcomes, an explicit
mapping from each planned example/scenario to a concrete fixture or test
scenario name, the required review-checkpoint cadence, and any unresolved
risks or assumptions. Every `#### Scenario:` in the change's delta spec SHALL
be traceable to at least one fixture or automated test that the
implementation agent executes as validation evidence, rather than narrated
prose alone.

#### Scenario: Implementation agent blocks on a missing handoff artifact
- **WHEN** the implementation agent is asked to start work on a change whose
  directory has no `handoff.md` (or equivalent handoff section)
- **THEN** it stops and requests the missing handoff content before beginning
  implementation

#### Scenario: Every spec scenario maps to an executable fixture
- **WHEN** the implementation agent completes the tasks tied to a delta
  spec's requirement
- **THEN** each of that requirement's `#### Scenario:` entries has at least
  one corresponding fixture or automated test that was executed, and the
  agent cites that evidence rather than asserting completion from re-reading
  the spec

#### Scenario: Handoff contract carries forward defer decisions
- **WHEN** the planning agent marks part of a request as deferred/non-goal
- **THEN** the handoff artifact explicitly lists that deferral so the
  implementation agent does not attempt to build the deferred scope

## Non-Goals

- This change does not alter `AGENTS.md`, `CLAUDE.md`, or
  `.github/copilot-instructions.md`.
- This change does not implement the `capability-gap-analysis` skill
  referenced by `requirements-to-spec-orchestrator`/`proposal-generator`; the
  planning agent instead reuses `openspec-explore`'s existing backlog
  alignment step.
- This change does not modify CI workflows, branch protection rules, or
  repository permissions.
- This change does not grant the planning agent any product-code write
  access, build/test execution, worktree creation, or PR authority.
- This change does not change how already-active OpenSpec changes are
  tracked or archived.
- This change does not add a separate custom review agent; the implementation
  agent uses the existing `rubber-duck` skill and built-in `code-review` agent
  for section and pre-handoff review checkpoints.
