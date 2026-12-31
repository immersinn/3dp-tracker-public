---
name: openspec-pr-feedback
description: Address PR feedback end-to-end — failed CI pipelines, Copilot review suggestions, and human reviewer comments — then commit fixes and push.
argument-hint: "PR number or URL (optional: ci-only|comments-only|copilot-only)"
---

# OpenSpec PR Feedback

Use this skill to respond to any combination of PR feedback: broken CI checks,
automated Copilot code-review suggestions, and human reviewer comments. Exits
cleanly with a summary of what was fixed and what still needs a human decision.

## Inputs

- **PR number or URL** (required, or auto-detected from the current branch)
- **Filter** (optional): `ci-only`, `comments-only`, or `copilot-only` to
  narrow scope to one feedback category

## Workflow

### 1. Identify the PR

If no argument is given, detect the PR from the current branch:

```bash
gh pr view --json number,url,headRefName,baseRefName,state
```

Confirm the PR is open. If closed or merged, stop and report.

### 2. Load all feedback

Run these in parallel to gather the full picture:

```bash
# CI check status
gh pr checks <number> 2>&1

# Inline review comments (Copilot suggestions land here)
gh api repos/{owner}/{repo}/pulls/<number>/comments \
  --jq '[.[] | {id, path, line, body, user: .user.login}]'

# General (issue-level) comments
gh api repos/{owner}/{repo}/issues/<number>/comments \
  --jq '[.[] | {id, body, user: .user.login, created_at}]'

# Review submissions (approved / changes-requested / commented)
gh api repos/{owner}/{repo}/pulls/<number>/reviews \
  --jq '[.[] | {id, state, body, user: .user.login}]'
```

Substitute `{owner}` and `{repo}` from `gh repo view --json nameWithOwner`.

### 3. Triage feedback

Classify every piece of feedback before acting:

| Category | Source | Examples |
|---|---|---|
| **CI failure** | Failed check in `gh pr checks` | lint, tests, type-check, format |
| **Copilot suggestion** | Inline comment from `github-advanced-security[bot]` or `copilot[bot]` | code suggestion blocks |
| **Human comment** | Inline or general comment from a real user | "nit: rename this", "can you add a test for X?" |
| **Decision needed** | Any comment that implies a design/scope choice | "should this be configurable?" |

Flag "Decision needed" items immediately and ask the user before fixing.

### 4. Fix CI failures first

For each failed check:

1. Identify the check name and runner (look for workflow name in `gh pr checks`).
2. Fetch the failure log:
   ```bash
   gh run list --branch <head-branch> --limit 5
   gh run view <run-id> --log-failed
   ```
3. Fix the root cause locally (edit files, run the failing command, verify it passes).
4. Common patterns:
   - **Lint (ruff)**: `ruff check --fix <file>` then `ruff format <file>`
   - **Tests (pytest)**: run `uv run pytest <failing path> -x -q` and fix assertions
   - **Type errors**: resolve import/type issues in the flagged file
   - **Frontend (pnpm)**: `pnpm lint`, `pnpm test`, `pnpm build`

### 5. Apply Copilot suggestions

For each Copilot inline suggestion:

1. Read the comment body — Copilot wraps suggestions in a
   ` ```suggestion ` code block.
2. Evaluate: is the suggestion correct and in-scope? If unclear, ask the user.
3. Apply accepted suggestions directly to the file (do not use the GitHub UI).
4. If rejecting, note the reason in the output summary — do not reply on GitHub
   unless the user asks.

### 6. Address human reviewer comments

For each human comment:

1. Read and understand the request.
2. If it is a **nit / style fix**: apply immediately.
3. If it is a **behavior / design change**: stop and summarize for the user before acting.
4. If it is a **question** (not a request to change): draft a reply text and show
   it to the user; do not post to GitHub without explicit approval.

Do not post GitHub replies or resolve threads autonomously — only the user should
drive GitHub conversation state.

### 7. Verify fixes locally

After all edits, run the checks that were failing:

```bash
# Python
uv run ruff check src/ tests/
uv run ruff format --check src/ tests/
uv run pytest tests/ -x -q

# Frontend (if touched)
cd tools/print-lineage-ui && pnpm lint && pnpm test && pnpm build
```

Report exact pass/fail for each.

### 8. Commit and push

Group all fixes into one or more logical commits:

```bash
git add <changed files>
git commit -m "<type>: address PR feedback — <short description>"
git push
```

Use separate commits if CI fixes and reviewer-requested changes are logically
distinct.

### 9. Report

```markdown
## OpenSpec PR Feedback Summary: PR #<number>

### CI Fixes
- <check name>: <what was wrong> → <what was changed>

### Copilot Suggestions
- Accepted (<N>): <brief description of each>
- Rejected (<N>): <brief reason for each>

### Reviewer Comments
- Fixed (<N>): <brief description of each>
- Needs user decision (<N>): <list the open questions>

### Verification
- <check>: PASS | FAIL | not run (reason)

### Push
- Commit(s): <sha> — <message>
- Branch up to date: yes/no

### Still open
- <anything that requires human input or a follow-up PR>
```

## Guardrails

- Never push without verifying fixes pass the originally-failed checks.
- Never post GitHub comments or resolve review threads without user approval.
- Never apply a Copilot suggestion that changes API contracts, data models,
  or test semantics without confirming with the user first.
- If two feedback items conflict (e.g., a human comment contradicts a Copilot
  suggestion), surface the conflict and ask before acting.
- Scope is limited to the current PR branch — do not touch `dev` or `main`.

## Related Skills

- `openspec-work` — if reviewer feedback implies scope expansion, propose via OpenSpec first
- `repo-session-closeout` — wrap up after feedback is addressed
- `openspec-review-done-work` — full spec-vs-implementation audit when all feedback is cleared
