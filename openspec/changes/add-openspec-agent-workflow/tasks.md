---
status: proposed
change-id: add-openspec-agent-workflow
---

# Tasks: Add OpenSpec Agent Workflow (Planner + Implementer Tooling)

## 0. Start

- [ ] 0.1 Check out change and mark as in progress

## 1. Verify runtime custom-agent format before authoring

- [ ] 1.1 Re-verify the current CLI's custom-agent discovery path and
      frontmatter schema (via `/agent`, `/help`, `/env`, or current published
      CLI docs) since `design.md` records this as an explicit, unverified
      assumption at proposal time
- [ ] 1.2 Update `design.md`'s "Runtime Custom-Agent Format" section with the
      confirmed schema (or file a follow-up note if it differs materially
      from the assumption)

## 2. Phase 1 — Scoped instruction files

- [ ] 2.1 Create `.github/instructions/print-lineage-backend.instructions.md`
      with `applyTo: "tools/print-lineage/**"` and backend-specific
      conventions (Python 3.11+, `uv`, Ruff, pytest, FastAPI, src-layout)
- [ ] 2.2 Create `.github/instructions/print-lineage-frontend.instructions.md`
      with `applyTo: "tools/print-lineage-ui/**"` and frontend-specific
      conventions (React + TypeScript + Vite, ESLint, Prettier, Vitest,
      Tailwind, react-flow)
- [ ] 2.3 Confirm the two `applyTo` globs do not overlap against the current
      repository file tree

## 3. Phase 2 — Planning-only custom agent

- [ ] 3.1 Author `.github/agents/openspec-planner.agent.md` per the verified
      schema from Section 1, composing `requirements-intake`,
      `openspec-explore`, `example-extraction`, and `openspec-create`
- [ ] 3.2 Add diagram, data-model, documentation-plan, and test-plan check
      steps to the agent's workflow
- [ ] 3.3 Add a mandatory `rubber-duck` review step before the agent presents
      a proposal package as ready for approval
- [ ] 3.4 Add explicit constraints: `openspec/**`-only file access, no
      product-source edits, no builds/tests-as-implementation, no worktree
      creation, no PR creation
- [ ] 3.5 Add a step producing the `handoff.md` artifact described in
      Section 5

## 4. Phase 3 — Implementation custom agent

- [ ] 4.1 Author `.github/agents/openspec-implementer.agent.md` per the
      verified schema from Section 1, requiring `handoff.md` (or equivalent)
      as a precondition before implementation begins
- [ ] 4.2 Wire in the mandatory isolated-worktree workflow (reuse
      `openspec-work`'s worktree/branch/PR steps) as a hard precondition
      before any file edit
- [ ] 4.3 Add a mid-change review-checkpoint step invoked after each
      completed non-trivial top-level `tasks.md` section, plus a final
      pre-handoff review
- [ ] 4.4 Add an explicit constraint that handoff is only via push + PR to
      `dev`, never a direct commit/push to `dev`/`main`

## 5. Phase 4 — Handoff contract and fixture/scenario validation

- [ ] 5.1 Define the `handoff.md` template (or equivalent section) with the
      required fields: scope summary + non-goals/defer list, check outcomes,
      example-to-fixture mapping, review-checkpoint cadence, open
      risks/assumptions
- [ ] 5.2 Update `.github/skills/openspec-create/SKILL.md` and
      `.github/skills/openspec-work/SKILL.md` to reference `handoff.md`
      alongside `proposal.md`/`design.md`/`tasks.md`/`effort.md`
- [ ] 5.3 Update `.github/skills/workflow-info/SKILL.md` to list the two new
      agents and the handoff artifact in the workflow map
- [ ] 5.4 Define how each delta-spec `#### Scenario:` maps to a concrete
      fixture/test (backend: pytest fixture; frontend: Vitest/RTL scenario)
      that the implementation agent must execute as evidence

## 6. Validation

- [ ] 6.1 Exercise the planner → handoff → implementer flow on a small
      fixture change to confirm the handoff artifact's required fields are
      actually produced and consumed
- [ ] 6.2 Confirm the planning agent declines a requested implementation
      action (product edit, build, worktree, or PR) in a manual check
- [ ] 6.3 Confirm the implementation agent refuses to proceed without a
      worktree and without a `handoff.md`
- [ ] 6.4 Run `openspec validate add-openspec-agent-workflow --strict
      --no-interactive` and resolve any issues

## 7. Pull request handoff

- [ ] 7.1 Push the branch and open a PR targeting `dev`
- [ ] 7.2 Record reviewer feedback and update tasks/effort accordingly
