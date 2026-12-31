---
name: openspec-work
description: Execute an approved OpenSpec change end-to-end using mandatory worktree workflow, implementation guardrails, validation, and PR handoff.
argument-hint: "approved change-id"
---

# OpenSpec Work

Use this skill only after proposal approval.

## Required Setup

1. Read change docs in order:
   - `openspec/changes/<change-id>/proposal.md`
   - `openspec/changes/<change-id>/design.md` (if present)
   - `openspec/changes/<change-id>/tasks.md`
2. Confirm task `0.1` exists; check it off only after entering the change
   worktree/branch.

## Mandatory Feature Workflow (required)

1. **Reuse or create the change worktree**
   ```bash
   git fetch origin
   git worktree list
   git branch --all --list "*copilot/<change-id>"
   gh pr list --base dev --head copilot/<change-id> --state open \
     --json number,isDraft,url
   ```
   - If the matching worktree and branch already exist, continue there.
   - If a local branch exists without a worktree, attach it:
     ```bash
     git worktree add ../wt-<change-id> copilot/<change-id>
     ```
   - If only the remote branch exists, restore it into a worktree:
     ```bash
     git worktree add -b copilot/<change-id> ../wt-<change-id> \
       origin/copilot/<change-id>
     ```
   - Otherwise create both from updated `origin/dev`:
     ```bash
     git worktree add -b copilot/<change-id> ../wt-<change-id> origin/dev
     ```
   - Reuse an existing open or draft PR for the branch. Record its number for
     later updates; do not create a duplicate.

2. **Install repository dependencies in the worktree**
   ```bash
   cd tools/print-lineage
   uv sync --group dev
   cd ../print-lineage-ui
   pnpm install --frozen-lockfile
   cd ../..
   ```

3. **Drift check before coding**
   ```bash
   git status
   openspec list
   openspec show <change-id>
   ```

4. **Start the change**
   - Confirm task `0.1` exists and check it off on the change branch when work
     begins.

5. **Implement by dependency order**
   - Follow explicit task/design dependencies rather than section numbering
     alone.
   - Keep diffs scoped to approved change.
   - In GitHub Copilot CLI, use the built-in `/fleet` capability to run
     parallel sub-agents only when it is supported and tasks have no dependency,
     ordering, or shared-file overlap. Otherwise follow dependency order
     sequentially.
   - **Log effort continually:** if `openspec/changes/<change-id>/effort.md`
     exists, update its **Actual** table row for a `tasks.md` section as soon
     as that section is completed. Preserve its proposal-time **Estimate** and
     fill the matching **Work time**, **Effort vs. estimate**, **Token/tool
     usage (if observable)**, and **Notes** columns. If usage is unavailable,
     write `Not observable`; never estimate or guess it.
6. **User decision gates (pause and ask)**
   Ask user before proceeding when a choice affects:
   - architecture or data model,
   - security/privacy behavior,
   - breaking API/CLI behavior,
   - scope expansion beyond approved tasks.
7. **Validate and test**
   - Run relevant lint/tests for touched modules.
   - Re-run OpenSpec validation:
     ```bash
     openspec validate <change-id> --strict --no-interactive
     ```
8. **Update tasks**
   - Mark done only when implemented and verified.
   - Mark truly skipped items as `n/a` with reason in notes/PR.
   - If `effort.md` exists, fill in its **Total actual** row and the
     dedicated **Variance vs. estimate** / **Root cause** fields below the
     table now that all sections are logged. Do not invent a Notes row.
9. **Push and update the PR to `dev`**
   ```bash
   git add <files>
   git commit -m "<type>: <summary>"
   git push -u origin HEAD
   gh pr list --base dev --head "$(git branch --show-current)" --state open \
     --json number,isDraft,url
   ```
   - If a PR exists, update its title/body/checklist with `gh pr edit <number>`
     and preserve or advance its draft state as appropriate.
   - Create a draft PR only when no open PR exists:
     ```bash
     gh pr create --draft --base dev --head "$(git branch --show-current)" \
       --title "<title>" --body "<body>"
     ```

## Output Format

```markdown
## OpenSpec Work Update: <change-id>
- Branch/worktree: ...
- Tasks completed: ...
- Decisions needed from user: ...
- Validation/test results: ...
- Effort logged: yes/no (link to effort.md status)
- PR: <url or status>
```

## Guardrails

- Never implement feature work directly on local `main` or `dev`.
- Do not mark tasks complete without validation evidence.
- Keep proposal/spec/task files aligned with actual implementation.
- Install dependencies inside the worktree using each project lockfile.
- GitHub Copilot CLI `/fleet` may use parallel sub-agents only when supported
  and file ownership is independent; otherwise work sequentially.
- Keep `effort.md`'s Actual section current as sections complete — do not defer all logging to the end of the change.
- Reuse the change branch, worktree, and open/draft PR when present.

## Related Skills

- `openspec-status` — determine what to work on next
- `openspec-review-done-work` — objective completion verification before cleanup
- `repo-session-closeout` — quality gates, commit/push, and handoff
- `openspec-cleanup` — post-merge archive and validation
- `workflow-info` — end-to-end workflow map
