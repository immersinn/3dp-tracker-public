# User Stories (draft)

STUB. Each story should end up with acceptance outcomes that map to
`#### Scenario:` entries in `specs/app-graph/spec.md`.

> Per D13 (it.3), these stories are a planning aid for *this change*. In
> AppGraph itself they become `Actor` + `Goal` facts, not a `UserStory` node.

## Roles

- **Coding agent** — Claude Code / Copilot CLI session working in the repo.
- **Developer** — human owner directing agents and reviewing PRs.
- **Reviewer** — human or review agent checking a PR.

## Stories

### US-1: Trace a requirement to its verification
As a coding agent, I want to ask which tests verify a requirement's
scenarios, so that I can confirm coverage before changing behavior.
- Acceptance: `appgraph trace <requirement>` returns scenarios, linked tests,
  and code units as JSON; missing links are reported explicitly.

### US-2: Assess impact of a code change
As a coding agent, I want the requirements and tests affected by the files I
changed, so that I run the right tests and update the right specs.
- Acceptance: `appgraph impact --files …` returns affected tests, scenarios,
  and requirements (transitively via `dependsOn`).

### US-3: Formalize a natural-language ask
As a developer, I want an agent to turn my request into a user story linked
to existing requirements and domain concepts, so that intent is captured
before code.
- Acceptance: agent produces a Turtle patch that passes `appgraph validate`.

### US-4: Keep diagrams aligned with the system (STUB)
As a reviewer, I want sequence-diagram participants bound to components and
code units, so that I can see when a diagram no longer matches the code.

### US-5: Find coverage gaps
As a developer, I want a report of requirements without scenarios and
scenarios without tests, so that I can prioritize verification work.

### US-6: Ground SDLC artifacts in the domain (STUB)
As a coding agent, I want requirements linked to printing-process concepts,
so that domain questions route to the right specs and code.

### US-7: Delivery history (Phase 3 STUB)
As a reviewer, I want to see which change/PR introduced or modified a
requirement.

## Out of Scope (current draft)

- Deployment log ingestion; cross-repo graphs; UI views (Phase 5).
