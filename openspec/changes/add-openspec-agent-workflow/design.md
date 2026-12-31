# Design: Add OpenSpec Agent Workflow (Planner + Implementer Tooling)

## Context

This repository already runs a mature OpenSpec skill set under
`.github/skills/` (proposal creation, exploration, requirements intake,
example extraction, implementation, review, cleanup) and prompt files under
`.github/prompts/`. What it lacks is (a) path-scoped instruction files that
narrow conventions to one stack, and (b) two persistent, runtime-selectable
**custom agents** — one that only plans and one that only implements — built
on top of the existing skills rather than duplicating them.

Repository path evidence gathered before drafting this proposal:

| Item | Evidence |
|---|---|
| Backend root | `tools/print-lineage/` (contains `pyproject.toml`, `src/lineage/`, `tests/`) |
| Frontend root | `tools/print-lineage-ui/` (contains `package.json`, `src/components`, `src/pages`, vitest/eslint/prettier scripts) — **not** a top-level `frontend/` as `copilot-instructions.md` narrative implies; the path was verified directly against the working tree rather than assumed from prose |
| Instruction file mechanism | CLI help (`/help` → "Copilot respects instructions from these locations") lists `.github/instructions/**/*.instructions.md` as a first-class, documented location, scoped via frontmatter |
| Skills already covering planning sub-steps | `.github/skills/requirements-intake`, `openspec-explore`, `example-extraction`, `proposal-generator`, `openspec-create`, `rubber-duck` all exist today under `.github/skills/` |
| Missing referenced skill | `requirements-to-spec-orchestrator` and `proposal-generator` reference a `capability-gap-analysis` skill that does not exist under `.github/skills/` in this repo — a pre-existing gap this change does not fix; the planning agent design routes around it via `openspec-explore`'s existing "backlog alignment check" step |
| Custom-agent selection UX exists | CLI help lists `/agent - Browse and select agents: /agent [name]` under "Agent Environment", confirming custom agents are a supported runtime concept in this CLI |

## Runtime Custom-Agent Format — Explicit Assumption

**This is the one open technical assumption this proposal makes, and it MUST
be re-verified at the start of implementation before any `.agent.md` file is
authored.**

The CLI's own `/help` output (checked while authoring this proposal) confirms
`/agent` exists to browse/select agents but does **not** document the file
naming convention, discovery path, or frontmatter schema for custom agent
definitions in this CLI version. No `.github/agents/` directory exists
anywhere in this repository today.

The assumed format below is inferred from the **observed, real-world
convention** used for GitHub Copilot custom agents in other repositories on
this machine (not from this repo, and not from official, version-pinned CLI
documentation):

- **Location:** `.github/agents/<agent-name>.agent.md`
- **Frontmatter:** YAML front matter with at minimum `description` (string)
  and `tools` (list of allowed tool/tool-group identifiers); an optional
  `name` field overrides the filename-derived agent name.
- **Body:** free-form markdown instructions — role, architecture context,
  approach, output format, and explicit constraints (e.g. "DO NOT modify
  files", "DO NOT run commands").

**Assumption risk:** if the installed CLI version's actual custom-agent
schema differs (different frontmatter keys, a different discovery directory,
or a different file extension), the Phase 2/3 tasks in the follow-up
implementation change must first confirm the current schema (e.g. via
`/agent`, `/help`, `/env`, or current published CLI docs) and adjust file
location/frontmatter accordingly before authoring `openspec-planner.agent.md`
and `openspec-implementer.agent.md`. This proposal's requirements are written
against agent **behavior and scope**, not the literal frontmatter syntax, so
that a schema correction does not require a spec change — only an
implementation adjustment.

## Goals / Non-Goals

**Goals**
- Give backend and frontend work non-overlapping, automatically-scoped
  instruction context.
- Provide one persistent planning agent that composes existing planning
  skills plus new checks (diagrams, data model, documentation plan, test
  plan, defer decisions) and cannot touch product code or open PRs.
- Provide one persistent implementation agent that always uses an isolated
  worktree, runs review checkpoints during (not only after) implementation,
  and can only hand off via push + PR to `dev`.
- Define a single, versionable handoff artifact so the implementation agent
  does not have to re-infer planning intent, deferred scope, or example
  fixtures from unstructured proposal prose.
- Make handoff scenarios/fixtures testable, not just descriptive.

**Non-Goals**
- Authoring the actual `.agent.md` / `.instructions.md` files (tracked by the
  follow-up implementation change).
- Replacing or renaming any existing skill under `.github/skills/`.
- Building the missing `capability-gap-analysis` skill.
- Changing branch protection, CI workflows, or repository permissions.

## Decisions

### Decision: Extend `assistant-skills`, not a new capability
**What**: All four requirements land as deltas on
`openspec/specs/assistant-skills/spec.md`.
**Why**: The capability already documents cross-cutting assistant tooling
(the `rubber-duck` skill). Agents and scoped instructions are the same kind
of "how the assistant operates in this repo" concern, not a new product
capability. Introducing a second capability for "agent workflow" would
duplicate ownership of a single conceptual area.
**Alternative rejected**: New `agent-workflow` capability — rejected because
it would fragment related assistant-tooling requirements across two spec
files with no clear boundary.

### Decision: Two instruction files, not one shared file
**What**: `print-lineage-backend.instructions.md`
(`applyTo: "tools/print-lineage/**"`) and
`print-lineage-frontend.instructions.md`
(`applyTo: "tools/print-lineage-ui/**"`).
**Why**: The two stacks have disjoint tool ecosystems (`uv`/Ruff/pytest vs.
`pnpm`/ESLint/Prettier/Vitest). A single shared file would either mix
irrelevant conventions into every load or require conditional sections the
`applyTo` mechanism already handles natively and exclusively.
**Alternative rejected**: One instructions file with subsections — rejected
because the CLI's own scoping (`applyTo`) already provides exact,
non-overlapping path matching; manual subsectioning would not prevent
irrelevant content from loading.

### Decision: Planning agent is proposal-scoped, not fully read-only
**What**: The planning agent may create/edit files under `openspec/**` (to
produce `proposal.md`, `tasks.md`, `design.md`, `effort.md`, and spec deltas)
but MUST NOT edit anything under `tools/print-lineage/**`,
`tools/print-lineage-ui/**`, or any other product path, and MUST NOT run
`git worktree`, `git push`, or `gh pr create`.
**Why**: "Never implementation" (per the approved scope) means never product
code or delivery actions — but the agent's entire job product *is* an
OpenSpec proposal package, which is inherently a set of file writes under
`openspec/`. Making the agent fully read-only would prevent it from doing its
job at all.
**Alternative rejected**: Fully read-only planning agent that only narrates a
proposal for a human to transcribe — rejected as needless friction; the
existing `openspec-create`/`proposal-generator` skills already write these
files directly and safely.

### Decision: Review checkpoints during implementation, not only at the end
**What**: The implementation agent's task/behavior contract requires it to
invoke a review checkpoint (reusing `rubber-duck` and/or the `code-review`
agent type) at least once per completed top-level `tasks.md` section with
non-trivial risk, in addition to a final pass before PR handoff.
**Why**: Matches this repo's existing guardrail (`effort.md` must be updated
per section, not only at the end) and catches drift earlier, when it is
cheaper to correct.
**Alternative rejected**: Single end-of-change review only — rejected as it
mirrors the exact "review only at the end" gap the approved scope calls out
as a risk to avoid.

### Decision: Handoff contract is a file, embedded in the change directory
**What**: A `handoff.md` (or an explicitly named section inside `tasks.md`)
in each change's `openspec/changes/<change-id>/` directory, produced by the
planning agent and required reading (in addition to `proposal.md`/
`design.md`/`tasks.md`) by the implementation agent before it starts.
**Why**: Keeps the contract co-located with the rest of the proposal package,
versioned with it, and reviewable in the same PR — consistent with how
`effort.md` already travels alongside `proposal.md`/`tasks.md`/`design.md`.
**Alternative rejected**: A separate top-level tracking file (e.g. a repo-wide
handoff log) — rejected as it would live outside the change directory and
drift out of sync with per-change approval state.

### Decision: Handoff contract required fields
**What**: `handoff.md` (or equivalent section) MUST contain, at minimum:
1. Approved scope summary and explicit non-goals/defer list (carried from
   `proposal.md`).
2. Diagram/data-model/documentation/test-plan check results from planning
   (pass/gap-noted, not just "done").
3. The example/scenario set produced during planning, each mapped to a
   concrete fixture or test scenario name the implementation agent must
   create or reuse.
4. Required review-checkpoint cadence for the implementation agent.
5. Any open risk or assumption the planning agent could not resolve (e.g.
   exactly the custom-agent runtime-format risk recorded above, when
   applicable to a given change).
**Why**: Without an explicit minimum field set, "handoff contract" is just a
label with no enforceable content, and the spec's scenarios for this
requirement would not be measurable.

### Decision: Fixture/scenario validation ties back to spec Scenarios
**What**: Every `#### Scenario:` produced for the handed-off change must be
traceable to at least one concrete fixture/test (pytest fixture for backend
scenarios, Vitest/RTL scenario for frontend scenarios, or an equivalent
scripted check) that the implementation agent runs as part of its own
validation, not merely narrated as satisfied.
**Why**: Prevents the common failure mode of marking `tasks.md` complete
based on prose re-reading of the spec rather than executed evidence — this
mirrors `openspec-review-done-work`'s existing emphasis on validation
evidence.
**Alternative rejected**: Free-form manual QA notes — rejected as
non-repeatable and not enforceable by `openspec validate` or CI.

## Architecture Overview

```
requirements-intake ─┐
openspec-explore ─────┼─► [openspec-planner.agent.md] ─► proposal package
example-extraction ───┤        │  + diagram/data-model/doc/test-plan checks    (proposal.md, tasks.md,
openspec-create ───────┘        │  + defer decisions                            design.md, effort.md,
                                 │  + rubber-duck pass                           specs/*, handoff.md)
                                 ▼
                         handoff.md (contract)
                                 │
                                 ▼
                 [openspec-implementer.agent.md]
                    │  + openspec-work (mandatory worktree)
                    │  + review checkpoints per section
                    │  + fixture/scenario validation
                    ▼
                push branch + PR to `dev`
```

## Data Model / Diagram Changes

None — this proposal defines documentation/agent-behavior artifacts only. No
database schema, API contract, or UI data model changes are introduced. The
"diagram/data-model/documentation/test planning checks" performed by the
planning agent are a **process step** applied to whatever future change it is
planning, not a data model owned by this change itself.

## Documentation Plan

Implementation of this change must update:
- `openspec/specs/assistant-skills/spec.md` (via archive of this change).
- `.github/skills/workflow-info/SKILL.md` — add the two new agents and the
  handoff contract to the workflow map so `workflow-info` stays authoritative.
- `.github/skills/openspec-create/SKILL.md` and `openspec-work/SKILL.md` —
  cross-reference the new `handoff.md` artifact where they already describe
  `proposal.md`/`design.md`/`tasks.md`/`effort.md`.

## Test Plan

Implementation validation must include:
- A fixture change exercised end-to-end through both new agents (or their
  underlying skill chain) to confirm the handoff contract's required fields
  are actually produced and consumed.
- Verification that the two instruction files' `applyTo` globs do not
  overlap (e.g. a lint/grep check that no path matches both globs).
- `openspec validate --strict --no-interactive` across all active changes
  after the new spec deltas are archived.
