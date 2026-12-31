# Change: Add rubber-duck review skill

## Why

The repository has several workflow skills for planning, implementation,
cleanup, and done-work review, but it does not have a lightweight "second set
of eyes" skill for in-progress work. When an agent has already done a chunk of
work, there is no standard repo-local skill that tells a different model family
to review the original request, the current state, and the work completed so
far for missed steps, gaps, or misalignment.

A dedicated `rubber-duck` skill would make this review pattern reusable and
consistent. It would help catch omissions early, resolve trivial gaps
immediately, and present remaining issues to the user in a compact,
decision-ready format.

## What Changes

### 1. Add a new `rubber-duck` skill
Add `.github/skills/rubber-duck/SKILL.md` defining a reusable review workflow
for "pause and sanity-check this work with another model family."

### 2. Require alternate-model review context
The skill SHALL instruct the caller to pass the initial user request, a summary
of work completed, and the current repo state to a review agent using a model
family different from the currently active model family.

### 3. Standardize gap handling
The skill SHALL distinguish between:
- **simple gaps** that can be addressed immediately and safely,
- **significant gaps** that should be escalated to the user with a summary,
  a proposed fix, and any required input.

### 4. Standardize user-facing output
The skill SHALL require the final assessment to be rendered as a markdown table
with columns appropriate to the findings so gaps, severity, disposition, and
next action are easy to scan.

## Impact

- Affected specs: `assistant-skills`
- Affected code:
  - `.github/skills/rubber-duck/SKILL.md`
- Related workflow:
  - complements `openspec-review-done-work` for a lighter-weight,
    in-progress review pass

## Non-Goals

- Replacing full OpenSpec completion reviews
- Forcing a single specific model vendor or model ID
- Automatically applying risky or cross-cutting changes without normal review
