---
name: openspec-status
description: Report current OpenSpec backlog and next steps. Run this to answer "what's in progress?", "what's next?", or "what's the backlog?" without manually reading each proposal.
argument-hint: "change-id to focus on, or blank for full status"
---

# OpenSpec Status

Use this skill to get a fast, complete picture of the project's OpenSpec state: what's active, what's pending, what tasks remain, and what the immediate next steps are.

## Steps

### 1. Load active state

```bash
openspec list          # Active changes (shows checked-off 0.1 = in progress)
openspec list --specs  # Deployed capabilities
```

### 2. Read proposals and task progress

For **each active change** returned by `openspec list`:

- Read `openspec/changes/<change-id>/proposal.md` — understand what and why
- Read `openspec/changes/<change-id>/tasks.md` — check `[ ]` vs `[x]` completion

If a `change-id` argument was provided, focus only on that change.

### 3. Classify each change

Assign one label per change:

| Label | Meaning |
|---|---|
| **SKELETON** | Future-phase placeholder; no implementation expected now |
| **PENDING** | Proposal written, not yet approved or started (task 0.1 unchecked) |
| **IN PROGRESS** | Task 0.1 checked off; implementation underway |
| **BLOCKED** | Has a stated blocker or unresolved open question |
| **READY TO ARCHIVE** | All tasks checked; awaiting `openspec archive` |

### 4. Identify next actions

For each non-skeleton change, derive the immediate next action:

- **PENDING**: "Approve proposal, then run openspec-change-orchestrator in apply mode"
- **IN PROGRESS**: List the first unchecked task (`[ ]`) as the next action
- **BLOCKED**: State the blocker
- **READY TO ARCHIVE**: "Run `openspec archive <change-id> --yes`"

### 5. Output format

Prefer a **table-first** summary (markdown, concise). Use this as the default:

```markdown
## OpenSpec Status — <date>

### Active Changes

| Change | Summary (Why) | Status | Phase | Next action | Remaining |
|---|---|---|---|---|---|
| <change-id> | <one-line description from proposal Why> | IN PROGRESS / PENDING / BLOCKED / SKELETON / READY TO ARCHIVE | <phase if relevant> | <specific next task or command> | <N unchecked of M> |

### Deployed Capabilities (specs/)

| Capability |
|---|
| <spec-name> |

### Skeleton / Future-Phase

| Change | Note |
|---|---|
| <change-id> | <one-line reason it is skeleton/future-phase> |

### Recommended Next Step
<single most important thing to do right now, with the exact command or task>
```

If the user explicitly asks for narrative/bullets, provide the same content in the previous sectioned format.

## Notes

- `add-personal-organizer` is Phase 1 (foundational — must be complete before Phase 2 or 3 work can start)
- `add-smart-note-assist` depends on the `gt add` CLI from `add-personal-organizer`
- `add-shared-web-app` and `add-knowledge-graph-agents` are skeleton placeholders; do not start them until Phase 1 is deployed
- Archive changes promptly after deployment so `openspec list` stays clean
- If task 0.1 is unchecked, the change has not been formally started — check in with user before treating it as in progress

## Related Skills

- `openspec-explore` — shape scope and dependencies before proposal updates
- `openspec-work` — execute approved change tasks end-to-end
- `openspec-review-done-work` — verify done-vs-spec with evidence
- `openspec-cleanup` — archive merged changes and keep backlog clean
- `workflow-info` — high-level process and skill sequencing
