---
name: openspec-explore
description: Explore and shape candidate OpenSpec changes using current repo state, completed work, and active backlog before drafting a proposal.
argument-hint: "problem statement, idea, or capability area"
---

# OpenSpec Explore

Use this skill to turn a rough request into proposal-ready options grounded in current repository reality.

## Inputs

- User goal, constraint, or pain point.
- Scope hint (CLI, API, docs, infra, etc.) if provided.

## Workflow

1. **Load project context**
   ```bash
   openspec list
   openspec list --specs
   openspec spec list --long
   ```
   Also read:
   - `openspec/project.md`
   - `openspec/AGENTS.md`

2. **Inspect completed and in-flight work**
   - Review recent archives in `openspec/changes/archive/`
   - Review active `proposal.md` + `tasks.md` in `openspec/changes/*/`
   - Check relevant code/docs paths to avoid duplicating or conflicting work.

3. **Generate options**
   Build 2-4 realistic approaches. For each option include:
   - Problem framing and intended outcome
   - Affected capabilities/specs
   - Dependencies and sequencing
   - Risks/tradeoffs
   - Effort estimate (S/M/L)

4. **Define user stories + acceptance slices**
   - Write concrete user stories (`As a..., I want..., so that...`)
   - Map each story to measurable acceptance outcomes
   - Identify explicit out-of-scope items

5. **Backlog alignment check**
   - Flag overlaps with existing active changes
   - Recommend whether to:
     - create a new change,
     - extend an existing in-progress change, or
     - defer until a dependency is complete.

## Output Format

```markdown
## OpenSpec Explore Summary

### Current State
- Active changes: ...
- Relevant specs: ...
- Related completed work: ...

### Candidate Options
1. <Option name>
   - Scope:
   - Affected specs/code:
   - Risks:
   - Effort:

### Recommended Direction
- <single recommendation and why>

### Proposal-Ready Inputs
- Change intent:
- Draft change-id prefix (`add|update|remove|refactor-...`):
- Must-decide questions:
- Initial task breakdown:
```

## Guardrails

- Do not start implementation in explore mode.
- Prefer extending existing specs over creating duplicates.
- Surface unknowns that require user decision before proposal creation.
- If recommendation becomes implementation work, require: `git worktree` from `origin/dev`, push branch, and PR to `dev`.
