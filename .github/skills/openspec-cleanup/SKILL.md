---
name: openspec-cleanup
description: Close out delivered OpenSpec work by verifying PR/task completion, archiving after merge to dev, and keeping OpenSpec tracking clean.
argument-hint: "change-id and optional PR number"
---

# OpenSpec Cleanup

Use this skill after implementation PR is complete or merged.

This skill is commonly invoked from `repo-session-closeout` when a session
touched any `openspec/changes/<change-id>/` files.

## Cleanup Workflow

1. **Verify delivery status**
   - Confirm implementation branch and PR state.
   - Confirm PR merged into `dev` before archive actions.

2. **Checklist integrity**
   - Review `openspec/changes/<change-id>/tasks.md`.
   - Ensure each item is either:
     - `[x]` completed, or
     - explicitly marked `n/a` with reason.

3. **Create a dedicated cleanup worktree from updated `origin/dev`**
   ```bash
   git fetch origin
   git worktree add -b copilot/archive-<change-id> \
     ../wt-archive-<change-id> origin/dev
   cd ../wt-archive-<change-id>
   openspec list
   ```
   Perform all effort finalization and archive mutations in this worktree.
   Never archive by switching to or mutating local `dev`.

4. **Finalize effort summary**
   - If `openspec/changes/<change-id>/effort.md` exists:
     - Confirm the **Actual** table has an entry for every `tasks.md`
       top-level section and no completed section retains placeholders.
     - Finalize the **Total actual** table row and the dedicated **Variance vs.
       estimate** / **Root cause** fields below the table. Do not add or expect
       a Notes row.
     - Roll this into a short effort summary line for the cleanup output
       (estimated vs. actual, and the headline reason for any variance).
   - Grandfather older changes without `effort.md`: note "no effort tracking
     recorded (pre-template change)" and continue cleanup.

5. **Archive the change (post-merge)**
   ```bash
   openspec archive <change-id> --yes
   ```
   For tooling-only changes:
   ```bash
   openspec archive <change-id> --skip-specs --yes
   ```

6. **Validate OpenSpec health**
   ```bash
   openspec validate --changes --strict --no-interactive
   openspec validate --specs --strict --no-interactive
   ```

7. **Tracking hygiene**
   - Ensure archived change moved under `openspec/changes/archive/`.
   - Ensure active list no longer shows the change.
   - Commit and push `copilot/archive-<change-id>`, then open its dedicated
     archive PR to `dev`.

8. **Remove implementation worktree and branch**
   - Remove the worktree created during implementation (typically `../wt-<change-id>`):
     ```bash
     git worktree remove ../wt-<change-id>
     ```
     If the worktree has uncommitted changes, investigate before forcing removal.
   - Delete the local implementation branch:
     ```bash
     git branch -d copilot/<change-id>
     ```
   - Delete the remote branch if it still exists (may already be gone if PR was merged with branch deletion):
     ```bash
     git push origin --delete copilot/<change-id>
     ```
     A "remote ref does not exist" error here is expected and safe to ignore.

9. **Auto-merge cleanup PR (default behavior)**
   - After creating the cleanup PR, merge it immediately when mergeable and delete the branch.
   - Preferred command:
   ```bash
   gh pr merge <cleanup-pr-number> --merge --delete-branch
   ```
   - Then verify:
   ```bash
   gh pr view <cleanup-pr-number> --json state,mergedAt,mergeCommit
   git ls-remote --heads origin <cleanup-branch>
   ```
   - If merge is blocked (required checks/review), report blocker and exact next action instead of stopping at PR creation.
   - After merge, remove `../wt-archive-<change-id>` and delete the local
     cleanup branch.

10. **Verify complete workspace cleanup and synchronize `dev`**
   - Remove every remaining temporary worktree and local/remote task branch
     used for the change, including nonstandard branch names. Cleanup is not
     complete while any implementation or archive branch/worktree remains.
   - From the primary repository checkout, prune deleted remote refs and
     fast-forward local `dev`:
   ```bash
   git fetch origin --prune
   git checkout dev
   git pull --ff-only origin dev
   ```
   - Verify all task refs/worktrees are gone, local and remote `dev` resolve
     to the same commit, and the primary checkout is clean:
   ```bash
   git worktree list
   git branch --list '<implementation-branch>' '<cleanup-branch>'
   git ls-remote --heads origin '<implementation-branch>' '<cleanup-branch>'
   test "$(git rev-parse dev)" = "$(git rev-parse origin/dev)"
   git status --short --branch
   ```
   - Do not report cleanup complete until both branch/worktree removal and
     exact local/remote `dev` synchronization are verified.

## Output Format

```markdown
## OpenSpec Cleanup Complete: <change-id>
- PR merge state: ...
- Task checklist status: ...
- Effort summary: estimated <size/time> vs. actual <time> (variance: ...)
- Archive command used: ...
- Cleanup PR: <url/status>
- Cleanup PR merged: yes/no (reason if no)
- Post-archive validation: ...
- Task branches/worktrees removed: yes/no (details)
- Local `dev` synchronized with `origin/dev`: yes/no (commit)
- Follow-up needed: none / details
```

## Guardrails

- Do not archive unmerged implementation work.
- Do not leave unchecked tasks without explicit disposition.
- Keep OpenSpec backlog accurate immediately after merge.
- Never make archive mutations on local `dev`; use updated `origin/dev` in a
  dedicated cleanup branch/worktree.
- Never finish cleanup with task branches/worktrees still present or with
  local `dev` behind/ahead of `origin/dev`.

## Related Skills

- `repo-session-closeout` — invoke cleanup at end of OpenSpec-touching sessions
- `openspec-review-done-work` — verify checklist evidence before archive
- `openspec-status` — confirm active backlog is clean after archive
- `commit-message-composer` — reliable commit messages for cleanup/archive PRs
- `workflow-info` — high-level workflow and transition guidance
