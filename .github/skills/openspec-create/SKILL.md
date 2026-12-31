---
name: openspec-create
description: Create high-quality OpenSpec proposals from explore output or direct user requirements with strict scope, decision, and alignment checks.
argument-hint: "explore summary or requested change details"
---

# OpenSpec Create

Use this skill to produce a complete, valid OpenSpec proposal package.

## Preconditions

1. Read:
   - `openspec/AGENTS.md`
   - `openspec/project.md`
2. Load state:
   ```bash
   openspec list
   openspec list --specs
   openspec spec list --long
   ```

## Authoring Workflow

1. **Normalize input**
   - If input came from `openspec-explore`, reuse its recommended direction.
   - If input is direct from user, derive scope, assumptions, and exclusions.

2. **Pick change-id**
   - Verb-led, kebab-case, unique: `add-*`, `update-*`, `remove-*`, `refactor-*`.
   - Confirm no collision under `openspec/changes/` or `openspec/changes/archive/`.

3. **Create proposal package**
   ```bash
   mkdir -p openspec/changes/<change-id>/specs/<capability>
   ```
   Required files:
   - `openspec/changes/<change-id>/proposal.md`
   - `openspec/changes/<change-id>/tasks.md`
   - `openspec/changes/<change-id>/specs/<capability>/spec.md`
   - `openspec/changes/<change-id>/effort.md`
   Optional (required for cross-cutting/high-risk):
   - `openspec/changes/<change-id>/design.md`

4. **Estimate effort**
   Create `openspec/changes/<change-id>/effort.md` from this template. Populate
   the overall and per-section estimates at proposal time; leave actual fields
   for continual updates during `openspec-work`.

   ```markdown
   # Level of Effort: <change title>

   ## Estimated

   **T-shirt size:** <Small|Medium|Large>
   **Estimated time:** <range>

   ### Basis for estimate

   - **Scope:** <capabilities and files>
   - **Dependencies/architecture:** <new dependencies, schema, or design impact>
   - **Sequencing:** <task dependencies and safe parallel work>

   ## Actual

   _Fill in continually as each top-level `tasks.md` section is completed._

   | Section | Task(s) | Estimate | Work time | Effort vs. estimate | Token/tool usage (if observable) | Notes |
   |---|---|---|---|---|---|---|
   | 0. Start | 0.1 | <estimate> | — | — | — | |
   | <section> | <tasks> | <estimate> | — | — | — | |
   | **Total actual** | | <overall estimate> | **—** | **—** | **—** | |

   **Variance vs. estimate:** _TBD_
   **Root cause (if variance > ~25%):** _TBD_
   ```

   Add one Actual row for every top-level `tasks.md` section. Do not invent
   token or tool usage when it is not observable. Variance and root cause are
   dedicated fields below the table, not table rows or substitutes for Notes.

5. **Minimum quality bar (must pass)**
   - `proposal.md` clearly states **Why**, **What Changes**, **Impact**.
   - `tasks.md` starts with:
     ```markdown
     ## 0. Start
     - [ ] 0.1 Check out change and mark as in progress
     ```
   - Delta spec uses `ADDED|MODIFIED|REMOVED|RENAMED Requirements`.
   - Every requirement has at least one `#### Scenario:`.
   - Scope boundaries and explicit non-goals are documented.
   - Open decisions are explicit and actionable.
   - `effort.md` exists with a completed **Estimated** section.

6. **Alignment + conflict check**
   - Verify against active changes and current specs.
   - Resolve overlaps (merge scope, split scope, or defer).

7. **Validate**
   ```bash
   openspec validate <change-id> --strict --no-interactive
   ```

## Output Format

```markdown
## Proposal Created: <change-id>
- Files created: ...
- Affected capabilities: ...
- Key decisions captured: ...
- Estimated effort: <t-shirt size> (<time range>) — see effort.md
- Open questions requiring user approval: ...
- Validation: pass/fail + command output summary
```

## Guardrails

- No implementation in create mode.
- Do not leave ambiguous acceptance criteria.
- If uncertainty materially changes scope, stop and ask focused questions.
- Record that implementation must use worktree branch + push + PR to `dev` (see `openspec-work`).
