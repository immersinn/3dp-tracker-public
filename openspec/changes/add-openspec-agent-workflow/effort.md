# Level of Effort: Add OpenSpec Agent Workflow (Planner + Implementer Tooling)

## Estimated

**T-shirt size:** Large
**Estimated time:** 10–16 hours

### Basis for estimate

- **Scope:** One capability (`assistant-skills`) extended with four
  requirement areas spanning two new instruction files, two new custom agent
  definitions, and a shared handoff contract touching three existing skill
  docs (`openspec-create`, `openspec-work`, `workflow-info`).
- **Dependencies/architecture:** No product code, schema, or CI changes.
  Primary risk is the unverified runtime custom-agent format (frontmatter
  schema/discovery path), which must be re-confirmed before Phase 2/3 files
  are authored — see `design.md`. Getting this wrong would require rework of
  both agent files.
- **Sequencing:** Section 1 (format verification) must complete before
  Sections 3–4 (agent authoring). Section 2 (instruction files) is
  independent and can run in parallel with Section 1. Section 5 (handoff
  contract) depends on both Sections 3 and 4 being drafted since it documents
  the interface between them. Section 6 (validation) depends on all prior
  sections. Section 7 (PR handoff) is last.

## Actual

_Fill in continually as each top-level `tasks.md` section is completed._

| Section | Task(s) | Estimate | Work time | Effort vs. estimate | Token/tool usage (if observable) | Notes |
|---|---|---|---|---|---|---|
| 0. Start | 0.1 | — | — | — | — | |
| 1. Verify runtime custom-agent format | 1.1–1.2 | 1h | — | — | — | |
| 2. Scoped instruction files | 2.1–2.3 | 2h | — | — | — | |
| 3. Planning-only custom agent | 3.1–3.5 | 3–4h | — | — | — | |
| 4. Implementation custom agent | 4.1–4.4 | 3–4h | — | — | — | |
| 5. Handoff contract | 5.1–5.4 | 2h | — | — | — | |
| 6. Validation | 6.1–6.4 | 2h | — | — | — | |
| 7. Pull request handoff | 7.1–7.2 | 0.5h | — | — | — | |
| **Total actual** | | 10–16h | **—** | **—** | **—** | |

**Variance vs. estimate:** _TBD_
**Root cause (if variance > ~25%):** _TBD_
