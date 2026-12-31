# OpenSpec TODO / Notes

Use this file as a lightweight inbox for ideas, follow-ups, mini-plans, and
rough notes that are not ready to become full OpenSpec changes yet.

## How to use this file

- Add quick notes under **Staging / Notes** whenever an idea comes up.
- Keep entries rough; bullets, fragments, links, and questions are fine.
- Do not worry about OpenSpec formatting here.
- Periodically ask an agent to review this file and help convert selected
  stubs into:
  - an OpenSpec explore summary,
  - a formal proposal under `openspec/changes/`,
  - GitHub issues,
  - documentation tasks,
  - or a simple implementation checklist.
- Agents should treat this as an input inbox, not an approved plan. Before
  creating proposals or implementing work, agents should still follow
  `openspec/AGENTS.md` and confirm scope/priority as needed.

## Entry template

```markdown
### <short title>

- **Type:** idea | bug | follow-up | docs | refactor | question
- **Priority:** high | med | low
- **Context:** <where this came from / links / related files>
- **Goal:** <what outcome I probably want>
- **Notes:**
  - <rough thought>
  - <open question>
- **Possible next step:** <explore / propose / implement / defer>
```

## Staging / Notes

Add new rough entries below this line.

---

### Project plan creation Copilot tool

- **Type:** idea
- **Priority:** low
- **Context:** Agent-assisted project plan creation.
- **Goal:** Create an initial guided flow for Project, BuildPart, and
  PlannedBoard creation.
- **Disposition:** Deferred candidate
  `add-assisted-project-plan-creation`; depends on approval of
  `add-bulk-planned-board-import` and requires full requirements intake.
- **Notes:**
  - Gather a Project entry from natural language and create it through existing
    APIs only after user confirmation.
  - Guide BuildPart creation and selection of relevant design files.
  - Guide board-plan creation using the future bulk-import workflow.
  - Consider a dedicated page combining agent chat with editable proposed-node
    cards for Project, BuildPart, and PlannedBoard stages.
  - Decide action confirmation, session/resume behavior, filesystem-selection
    constraints, partial failure recovery, and audit visibility.
- **Possible next step:** defer until `add-bulk-planned-board-import` is
  approved, then run full requirements intake
