---
status: proposed
change-id: add-openspec-agent-workflow
---

# Change: Add OpenSpec Agent Workflow (Planner + Implementer Tooling)

## Why

The `assistant-skills` capability currently provides individual skills
(`requirements-intake`, `openspec-explore`, `example-extraction`,
`proposal-generator`, `openspec-create`, `openspec-work`, `rubber-duck`, etc.)
but no repository-owned, runtime-loadable **agent** that chains them into a
single planning persona, and no dedicated implementation agent that enforces
this repo's mandatory worktree/PR delivery gate end-to-end. Two related gaps
compound this:

1. **Undifferentiated repo instructions.** `AGENTS.md` / `CLAUDE.md` /
   `.github/copilot-instructions.md` apply repo-wide. There is no scoped
   instruction file that lets an assistant load only backend
   (`tools/print-lineage/**`) or only frontend (`tools/print-lineage-ui/**`)
   conventions, so ownership boundaries between the two stacks are implicit
   rather than enforced by the tool's own `applyTo` scoping mechanism.
2. **No planner/implementer split.** Today, the same skills and the same
   session are used both to shape a proposal and to write code. Nothing stops
   a planning-oriented session from editing product source, and nothing
   defines a structured handoff artifact an implementation session can rely on
   instead of re-deriving intent from a raw proposal read.

This change adds a phased tooling workflow with two custom agent definitions,
one pair of scoped instruction files, and a documented handoff contract
between the two agents.

## What Changes

- **Phase 1 — Scoped instruction files.** Two new
  `.github/instructions/*.instructions.md` files (backend, frontend) using the
  CLI's documented `applyTo` glob scoping so each stack's conventions load
  only for files under its own path, with no overlapping `applyTo` globs
  between them.
- **Phase 2 — Planning-only custom agent.** A new `.github/agents/*.agent.md`
  definition that orchestrates the existing intake → explore → example →
  propose → review skill chain, adds explicit diagram, data-model,
  documentation-plan, and test-plan checks, runs a `rubber-duck` pass before
  handoff, and records explicit **defer** decisions for descoped work. This
  agent is restricted to `openspec/**` (and read-only elsewhere) and MUST NOT
  edit product source, run builds, create worktrees, or open PRs.
- **Phase 3 — Implementation custom agent.** A new `.github/agents/*.agent.md`
  definition that consumes an approved proposal, enforces the mandatory
  isolated-worktree workflow (`openspec-work`), implements/tests/documents the
  approved scope, invokes review-agent checkpoints at defined points (not only
  at the end), and hands off exclusively via push + PR to `dev` — never a
  direct commit to `dev`/`main`.
- **Phase 4 — Handoff contract and fixture/scenario validation.** A documented,
  file-based handoff contract (fields, location, required content) that the
  planning agent must produce and the implementation agent must consume, plus
  a requirement that example/scenario content produced during planning is
  carried forward as concrete fixtures/test scenarios the implementation agent
  validates against — not just prose acceptance criteria.

## Impact

- **Affected capability:** `assistant-skills` (extended; no new capability
  created).
- **Affected specs:** `openspec/specs/assistant-skills/spec.md` (delta only).
- **Affected implementation paths:**
  `.github/instructions/`, `.github/agents/`, and this capability's spec.
  No `tools/print-lineage/**` or `tools/print-lineage-ui/**` product code is
  touched by this proposal or its eventual implementation.
- **No breaking changes:** existing skills, prompts, and workflows are
  unchanged; the new agents are additive orchestration layers over them.
- **Runtime-format risk:** the exact custom-agent runtime file format
  (frontmatter fields, discovery path) is not documented in this CLI's
  published help output at authoring time. `design.md` records the observed
  convention this proposal assumes and how to re-verify it before
  implementation.

## Non-Goals

- Does not modify `AGENTS.md`, `CLAUDE.md`, or
  `.github/copilot-instructions.md`.
- Does not implement the `capability-gap-analysis` skill referenced by
  `requirements-to-spec-orchestrator` but absent from `.github/skills/`; the
  planning agent design instead reuses `openspec-explore`'s existing backlog
  alignment step.
- Does not change CI, build, or test tooling.
- Does not touch `TODO.md` or any other active OpenSpec change.
- Does not add a third custom review-agent definition. The implementation
  agent reuses the existing `rubber-duck` skill and built-in `code-review`
  agent at required checkpoints.
