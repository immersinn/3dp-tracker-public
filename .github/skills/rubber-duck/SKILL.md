---
name: rubber-duck
description: Review current work with a different model family, fix simple gaps, and escalate significant gaps in a table.
argument-hint: "initial request + summary of work done + relevant files/state + known assumptions"
---

# Rubber-Duck Review

Use this skill when you want a fast second-pass review of in-progress or
recently completed work before handing it off to the user.

## Goal

Check the current work against:
- the original user request,
- the work completed so far,
- the current repository state,

using a **different model family** from the current active model family.

The review should find missed steps, incorrect assumptions, scope drift,
misalignments, incomplete validation, or follow-up work that was not surfaced.

## Required Inputs

Provide the review pass with:

1. The original user request
2. A concise summary of what the active model already changed or concluded
3. The current relevant repository state:
   - changed files,
   - important code paths/spec files,
   - relevant command results,
   - any open errors or known limitations
4. Any assumptions or decisions already made autonomously

## Required Review Setup

Run the review with a model family different from the current active model
family. Prefer a full-capability review agent and explicitly override the model
when needed.

Examples:
- if the active model family is GPT, use Claude, Gemini, or another non-GPT
  family that is available
- if the active model family is Claude, use GPT, Gemini, or another non-Claude
  family that is available

If a different model family is not available, do **not** fake compliance.
Report that limitation to the user and explain that the rubber-duck pass could
not be completed as designed.

When using the Copilot CLI task tool, prefer a `general-purpose` or `explore`
agent with an explicit `model` override so the review does not accidentally run
on the same model family as the active model.

Example pattern:

```text
task(
  agent_type="general-purpose",
  model="<different-family-model>",
  description="Rubber-duck review",
  prompt="<original request + work summary + current state + assumptions>"
)
```

## Workflow

### 1. Restate the review target

Before invoking the alternate-model pass, package the review target clearly:
- what the user asked for,
- what was implemented or proposed,
- what files and state now exist,
- what still seems uncertain.

### 2. Ask for a gap-focused review

Tell the alternate-model reviewer to examine the work for:
- missing requested behavior,
- spec or workflow mismatches,
- incomplete implementation,
- risky assumptions,
- validation gaps,
- user-facing output mismatches,
- cleanup or closeout steps that were skipped.

### 3. Triage findings

Classify each finding into one of these buckets:

| Bucket | Meaning |
|---|---|
| **No gap** | Work is aligned and nothing further is needed |
| **Simple gap** | Small, low-risk omission that can be fixed safely now |
| **Significant gap** | Broader, riskier, or ambiguous issue that should be surfaced to the user |

### 4. Act on simple gaps

If a finding is a simple gap and the fix is safe, scoped, and consistent with
the request, fix it immediately before the final handoff.

Examples:
- missing checkbox/task status update
- missing small documentation line
- missing small wiring change already implied by the request
- output formatting that does not match the requested shape

Do **not** silently apply risky, architectural, cross-cutting, or
decision-sensitive changes in this step.

### 5. Escalate significant gaps

For any significant gap, report:
- what is missing or misaligned,
- why it matters,
- the proposed fix if one is clear,
- what user input or approval is needed, if any.

Examples:
- unclear product decision
- change that expands scope materially
- validation blocked by environment/tooling
- architectural change that was not part of the original ask

### 6. Produce a table-first handoff

Render the final assessment to the user as a markdown table. Choose columns
that fit the findings, but include enough detail to make each row actionable.

Recommended columns:

| Finding | Severity | Current status | Disposition | Proposed fix / next action | User input needed |
|---|---|---|---|---|---|

Rules:
- use one row per finding
- include at least one row even when no gaps are found
- when a simple gap was fixed, say so in `Disposition`
- when there are no gaps, mark the finding as `No gaps identified`

## Example Invocation

```markdown
Use `rubber-duck` for this task.

Original request: <paste user request>
Work completed: <summarize what changed>
Current state: <changed files, command results, blockers>
Assumptions: <list assumptions or say "none">
```

## Output Template

```markdown
## Rubber-Duck Assessment

| Finding | Severity | Current status | Disposition | Proposed fix / next action | User input needed |
|---|---|---|---|---|---|
| <finding> | <low/medium/high> | <what is true now> | <fixed/escalate/no gap> | <action or summary> | <none or exact input> |
```

## Guardrails

- Use a different model family from the active model family.
- Keep the review anchored to the original request and current repo state.
- Fix only simple, low-risk gaps autonomously.
- Escalate significant gaps instead of making speculative changes.
- Do not present the alternate-model review as authoritative if it was not run.
- Do not replace required repo workflows (OpenSpec, tests, PR flow, cleanup)
  with this skill; this is a second-pass sanity check, not a substitute.

## Related Skills

- `openspec-review-done-work` — deeper spec-vs-implementation completion review
- `repo-session-closeout` — end-of-session quality gates and handoff
- `workflow-info` — decide which repo workflow step should happen next
