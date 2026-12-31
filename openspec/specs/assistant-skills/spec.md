# assistant-skills Specification

## Purpose
TBD - created by archiving change add-rubber-duck-skill. Update Purpose after archive.
## Requirements
### Requirement: Rubber-Duck Review Skill
The repository SHALL provide a `rubber-duck` skill at
`.github/skills/rubber-duck/SKILL.md`. The skill SHALL define a reusable review
workflow that tells the active agent to restate the initial request, summarize
the work completed so far, describe the current repository state relevant to
the task, and request a review from a model family different from the current
active model family. The review SHALL check the work against the initial
request and the current state to identify missed steps, gaps, or misalignment.

#### Scenario: Review uses a different model family
- **WHEN** the active agent is working in one model family and invokes the
  `rubber-duck` skill
- **THEN** the skill instructions direct the agent to run the review with a
  different model family rather than the same active model family

#### Scenario: Review context includes request and current state
- **WHEN** the skill is followed for an in-progress implementation task
- **THEN** the review package includes the original request, a summary of work
  completed, relevant changed files or current state, and any known assumptions

### Requirement: Rubber-Duck Gap Disposition and Reporting
The `rubber-duck` skill SHALL instruct the reviewer to separate simple,
low-risk gaps from more significant issues. Simple gaps MAY be addressed
immediately when they are safe and well-scoped. Significant gaps SHALL be
escalated to the user with a concise summary of the problem, a proposed fix if
one is known, and explicit requested input when user decisions are needed. The
final assessment presented to the user SHALL be rendered as a markdown table
with columns appropriate to the findings, such as severity, finding, current
status, disposition, and next action.

#### Scenario: Simple gap is fixed before reporting
- **WHEN** the alternate-model review finds a small omission that can be
  resolved safely within the current task scope
- **THEN** the agent fixes the omission and records the outcome in the final
  assessment table

#### Scenario: Significant gap is escalated to the user
- **WHEN** the alternate-model review finds a larger gap that needs broader
  changes, user approval, or missing product input
- **THEN** the final assessment table includes the issue, why it matters, the
  proposed fix if available, and the exact user input needed

#### Scenario: Final assessment is table-formatted
- **WHEN** the review is complete
- **THEN** the user sees a markdown table summarizing findings and next actions
  instead of unstructured prose

### Requirement: Ontology-Agent Branch-Built UAT Skill

The repository SHALL provide an ontology-agent UAT skill with an executable
helper that builds a dedicated test image from the invoking worktree and runs
the approved deterministic ontology-agent UAT suite without source bind
mounts. The skill SHALL link the canonical UAT contract, deterministic suite,
live smoke source, and repository UAT guide.

The helper SHALL require an explicit live acknowledgement and explicit
environment-file path before it runs a real-provider smoke test. It SHALL
validate only the presence of the configured provider, model, and matching
credential; it SHALL pass the environment file only to the disposable
container at runtime and SHALL NOT print, source, commit, or bake credential
values into an image.

#### Scenario: Deterministic branch UAT runs without credentials

- **WHEN** a contributor invokes the skill helper in deterministic mode from a
  supported worktree
- **THEN** it builds the dedicated UAT image from that worktree revision
- **AND** it runs the approved deterministic ontology-agent UAT suite without
  loading an environment file or invoking a provider

#### Scenario: Live UAT requires explicit guarded configuration

- **WHEN** a contributor invokes the live UAT command
- **THEN** the helper refuses to start a container unless it receives explicit
  acknowledgement, an explicit environment-file path, a supported provider, a
  model, and the provider's matching credential
- **AND** it supplies the environment file only through Docker runtime
  configuration for the disposable live-test container

#### Scenario: Required live result is reported separately

- **WHEN** the branch-built UAT stage is reported for delivery
- **THEN** the deterministic suite result and required live-provider smoke
  result are recorded separately
- **AND** a deterministic pass does not conceal a missing, skipped, or failed
  live result

