## ADDED Requirements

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
