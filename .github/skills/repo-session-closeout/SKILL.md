---
name: repo-session-closeout
description: "Run the required end-of-session workflow: quality gates, status updates, sync, push, and handoff logging."
---

# Repo Session Closeout

Use this skill when wrapping up a work session or preparing a handoff.

## Required Inputs

- What was completed this session.
- What remains or is blocked.
- Changed files and their validation status.
- Any related GitHub issues.

## Closeout Workflow

1. **Track remaining work** — open follow-up GitHub issues for anything incomplete.

2. **Format and lint changed code** (Python files only):
   ```bash
   ruff format <changed files or src/>
   ruff check --fix <changed files or src/>
   ```

3. **Run quality gates** when code changed:
   ```bash
   pytest tests/          # run relevant test suite
   ```
   Report results to the user before continuing.

4. **Stage and commit** using the `commit-message-composer` skill to avoid escaping issues.

5. **Sync and push**:
   ```bash
   git pull --rebase
   git push
   git status            # should show clean / up to date with origin
   ```

6. **Clean up repository artifacts**:
   - Remove any temporary or scratch files created during the session.
   - Keep only files that belong in the repo long-term (see guidelines below).

7. **Verify** — confirm all intended changes are committed and pushed.

8. **Handoff** — summarise what changed, what is pending, and suggested next actions.

9. **OpenSpec handoff (conditional)**:
    - If this session touched any `openspec/changes/<change-id>/` implementation,
       tasks, proposal, or related files, run `openspec-cleanup` before final
       handoff.
    - If the implementation PR is not merged to `dev` yet, do not archive. In
       the handoff, explicitly state that `openspec-cleanup` is pending and list
       the exact trigger: "after merge to `dev`".

## File Organization Guidelines

**Keep in root (tracked):**
- `README.md`, `CLAUDE.md`, `AGENTS.md` — project reference files

**Keep in `docs/` (tracked):**
- Planning docs, research notes, meeting minutes, neighbourhood data summaries

**Keep in `openspec/` (tracked):**
- Change proposals, specs, design docs — managed by `openspec` CLI

**Delete or don't commit:**
- Scratch files, one-off notes, temporary outputs created during a session
- Files in `data/` that contain PII or raw exports (gitignored by default)

### Cleanup Checklist

Before pushing, verify:
```bash
git status           # no unexpected files
git diff --stat HEAD # review what's actually changing
```

## Guardrails

- Do not declare completion before push succeeds.
- If push fails, resolve and retry before handing off.
- Always run formatters before committing Python code.
- Keep status consistent with actual repo state.

## Related Skills

- `commit-message-composer` — reliable multi-line commit messages
- `openspec-change-orchestrator` — spec-driven development workflow
- `openspec-cleanup` — task checkbox integrity + post-merge archive/validation
