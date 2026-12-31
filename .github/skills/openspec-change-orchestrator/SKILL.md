---
name: openspec-change-orchestrator
description: Drive spec-first delivery with OpenSpec. Use when requests mention proposals, specs, changes, plans, architecture shifts, or when implementing an approved OpenSpec change.
argument-hint: "change-id or request summary"
---

# OpenSpec Change Orchestrator

Use this skill to run the repository's OpenSpec workflow end-to-end without skipping approval or validation gates.

## Required Context

1. Read `openspec/AGENTS.md`.
2. Read `openspec/project.md`.
3. Check active work:
   - `openspec list`
   - `openspec list --specs`

## Mode Selection

Choose one mode before editing files:

- Proposal mode: user asks to create/plan/spec a change, or request is ambiguous/high-impact.
- Apply mode: user asks to implement an approved change.
- Archive mode: user asks to archive deployed OpenSpec work.
- Defect mode: behavior-restoring bug fixes that need durable reproduction,
  regression, and delivery tracking use the non-default `bug-fix` schema.
- Direct-fix mode: only for typos or trivial restorations that do not need
  tracked diagnosis or regression work.

## Defect Mode

1. Confirm existing evidence defines the expected behavior. If it does not,
   use Proposal mode.
2. Create the change with
   `openspec new change fix-<short-name> --schema bug-fix`.
3. Complete `proposal.md` with observed/expected behavior, reproduction,
   evidence, restoration scope, regression acceptance, non-goals, and impact.
4. Complete `tasks.md` with diagnosis, minimal correction, regression,
   validation, and delivery tasks.
5. Run `openspec schema validate bug-fix` and require every artifact to be
   complete in `openspec status --change fix-<short-name>`. The current generic
   change validator still assumes spec deltas; do not add fake deltas to a true
   defect solely to satisfy it.
6. After implementation and merge, archive with `--skip-specs`.

## Proposal Mode

1. Pick unique verb-led change id: `add-*`, `update-*`, `remove-*`, `refactor-*`.
2. Create:
   - `openspec/changes/<change-id>/proposal.md`
   - `openspec/changes/<change-id>/tasks.md`
   - `openspec/changes/<change-id>/effort.md`
   - `openspec/changes/<change-id>/design.md` (when cross-cutting or high-risk)
   - delta specs under `openspec/changes/<change-id>/specs/<capability>/spec.md`
3. `tasks.md` MUST begin with a `## 0. Start` section as its first section:
   ```markdown
   ## 0. Start
   - [ ] 0.1 Check out change and mark as in progress
   ```
   This task is checked off on the implementation branch when work begins.
4. Use the `openspec-create` effort template with an estimate for every
   top-level task section and placeholder Actual fields.
5. Write deltas with:
   - `## ADDED|MODIFIED|REMOVED|RENAMED Requirements`
   - at least one `#### Scenario:` per requirement.
6. Validate:
   - `openspec validate <change-id> --strict --no-interactive`
7. Do not implement code until proposal approval.

## Apply Mode

1. Read in order:
   - `proposal.md`
   - `design.md` (if present)
   - `tasks.md`
2. Follow `openspec-work` to reuse or create a `copilot/*` worktree/branch from
   `origin/dev`, reuse any draft/open PR, and check off task `0.1` there.
3. Implement by dependency order. When supported in GitHub Copilot CLI, its
   built-in `/fleet` capability may run parallel sub-agents only for
   independent, nonconflicting files; otherwise execute sequentially.
4. Update each `effort.md` Actual row when its task section completes; never
   guess token/tool usage.
5. Run relevant tests/tooling for changed modules.
6. Mark task checklist complete only after work is actually done.
7. Re-run:
   - `openspec validate <change-id> --strict --no-interactive`
8. Push the branch and update the existing PR, creating one only if none exists.

## Archive Mode

1. Confirm exact change id.
2. Follow `openspec-cleanup`: finalize effort evidence, then archive on a
   dedicated cleanup branch/worktree created from updated `origin/dev`.
3. Use `--skip-specs` only when the approved change leaves canonical specs
   unchanged, including tooling-only work and `bug-fix` defects; validate the
   applicable schema/artifacts and canonical specs.

## Repo Guardrails

- Keep scope tight; avoid opportunistic redesign.
- If request references planning/proposals/specs, always use OpenSpec path first.
- Prefer modifying existing capability specs over creating duplicates.
- Ask focused clarifying questions when requirement ambiguity blocks correct deltas.
- Never implement or archive directly on local `main` or `dev`.

## Related Prompts

- `.github/prompts/openspec-proposal.prompt.md`
- `.github/prompts/openspec-apply.prompt.md`
- `.github/prompts/openspec-archive.prompt.md`
