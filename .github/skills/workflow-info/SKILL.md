---
name: workflow-info
description: High-level development workflow for this repository, including which skills to use at each stage and when to transition between them.
argument-hint: "optional: change-id, issue link, or short goal"
---

# Workflow Info

Use this skill when you want a fast, reliable view of the expected development
process and the right skills to run at each step.

## Default Flow

1. Clarify the request
   - Capture requirements and scope.
   - Skills: `requirements-intake`, `example-extraction` (when inputs are rough).

2. Explore OpenSpec state
   - Check active changes, dependencies, and backlog before creating new work.
   - Skills: `openspec-status`, `openspec-explore`.

3. Decide path
   - If existing approved change exists: implement it.
   - If no change exists: create proposal first.
   - Skills: `openspec-work` (implementation), `openspec-create` (new proposal),
     `proposal-generator` (structured draft support).

4. Execute implementation
   - Follow checklist order in `tasks.md`; keep statuses accurate as work lands.
   - Skills: `openspec-work`, `commit-message-composer`.

4a. Address PR feedback (after PR is open)
   - Fix failed CI checks, apply Copilot suggestions, and respond to reviewer comments.
   - Skill: `openspec-pr-feedback`.

5. Session closeout
   - Validate, commit, push, and summarize pending work.
   - Skill: `repo-session-closeout`.

6. Done-work verification (recommended before cleanup)
   - Run spec-aligned completion review with validation evidence.
   - Skill: `openspec-review-done-work`.

7. Post-merge OpenSpec cleanup
   - Verify checklist disposition, archive, and validate OpenSpec health.
   - Skill: `openspec-cleanup`.

## Decision Guide

- Need current backlog and what is next now:
  - Run `openspec-status`.
- Need to shape what to build before writing proposal:
  - Run `openspec-explore`.
- Need to create a proposal from requirements:
  - Run `openspec-create` (optionally `proposal-generator`).
- Need to implement an approved change end-to-end:
  - Run `openspec-work`.
- Ending a coding session:
  - Run `repo-session-closeout`.
- Need an objective "is this done vs spec" pass:
  - Run `openspec-review-done-work`.
- PR merged to `dev` and OpenSpec needs archiving:
  - Run `openspec-cleanup`.
- PR has CI failures, Copilot suggestions, or reviewer comments to address:
  - Run `openspec-pr-feedback`.

## Common Gaps and Prevention

1. Gap: Implementation done, tasks still unchecked.
   - Prevention: During implementation, update `tasks.md` as items are completed.

2. Gap: Session closed without OpenSpec hygiene.
   - Prevention: If OpenSpec files were touched, `repo-session-closeout` should
     call out `openspec-cleanup` (or run it when merge state allows).

3. Gap: Archived too early.
   - Prevention: Never archive before PR merge to `dev`.

## Quick Start Commands

```bash
openspec list
openspec list --specs
openspec show <change-id>
openspec validate <change-id> --strict --no-interactive
```

## Output Format

When invoked, respond with:

- Current phase recommendation (proposal vs implementation vs cleanup)
- Ordered next 3 actions
- Exact skills to invoke for each action
- Any blocker or dependency to resolve first
