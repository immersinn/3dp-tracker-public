---
name: proposal-generator
description: Auto-generate OpenSpec proposal artifacts from intake, gaps, and examples
category: spec-driven-development
tags:
  - openspec
  - proposal-generation
  - artifact-creation
applyTo: []
---

# Skill: Proposal Generator

Generate a complete, ready-to-review OpenSpec proposal from the structured intake, capability gaps, and normalized examples. This skill scaffolds `proposal.md`, `tasks.md`, `design.md`, and spec deltas in `openspec/changes/<id>/`, then validates with `openspec validate`.

## Overview

This is the final step in the requirements-to-spec workflow. You have:
- **Intake JSON** (What, Why, Users, Examples, Success Criteria, Exclusions)
- **Gap Analysis** (Capability Matrix, Gaps, Dependencies, Architectural Impacts)
- **Normalized Examples** (User Stories, Workflows, API Samples, Scenarios)

This skill now generates **OpenSpec proposal artifacts** that are ready for review and approval. The proposal is structured according to GoldenTriangle's [OpenSpec conventions](../../../openspec/AGENTS.md) and includes all necessary decision information for implementation.

## Trigger

Use this skill when:
- You have completed **requirements-intake**, **capability-gap-analysis**, and **example-extraction**
- You're ready to formalize a requirement into a proposal
- Part of the **requirements-to-spec-orchestrator** workflow (automatic)

## Workflow

### Setup

Before running this skill, ensure:
- You have the **intake JSON** (from requirements-intake)
- You have the **gap analysis JSON** (from capability-gap-analysis)
- You have the **examples JSON** (from example-extraction)
- You've read [openspec/AGENTS.md](../../../openspec/AGENTS.md) for proposal conventions
- You've read [openspec/project.md](../../../openspec/project.md) for project context

### Execution

1. **Generate unique `change-id`**:
   - Format: kebab-case, verb-led (add-, update-, refactor-, remove-)
   - Example: `add-unified-search`, `update-entity-schema`, `refactor-review-workflow`
   - Avoid: duplicate IDs (check `openspec/changes/`)
   - Tool: Use LLM to generate 2–3 options; user picks

2. **Scaffold directory**: Create `openspec/changes/<change-id>/`
   - Files to create:
     - `proposal.md` — Why/What/Decisions/Impact/Dependencies
     - `tasks.md` — Checklist of implementation tasks
     - `design.md` — Detailed architecture (if needed)
     - Spec deltas under `specs/` (one per affected capability)

3. **Draft `proposal.md`** using template:

   ```markdown
   # Proposal: [Feature Name]
   
   **ID**: `<change-id>`
   **Status**: Proposed (awaiting approval)
   **Date**: YYYY-MM-DD
   
   ## Why
   
   [From intake: motivation, problem_statement, pain_points, business_goal]
   
   ### Problem Statement
   [1-2 sentence description of the gap]
   
   ### Pain Points
   - [pain point 1]
   - [pain point 2]
   
   ### Business Goal
   [What success looks like]
   
   ## What
   
   [From intake and gap analysis: one-line scope + desired behaviors]
   
   **Scope**: [one-line description]
   
   **Out of Scope**:
   - [explicit exclusion 1]
   - [explicit exclusion 2]
   
   ## Desired Behavior
   
   [From examples: 2–3 key examples that illustrate the feature]
   
   ### Example: [name]
   [Normalized example from example-extraction]
   
   ## Key Decisions
   
   [From gap analysis: architectural choices, design options, alternatives considered]
   
   | Decision | Rationale | Alternatives |
   |---|---|---|
   | [decision 1] | [why] | [what else could we do] |
   | [decision 2] | [why] | [what else could we do] |
   
   ## Impacts & Dependencies
   
   [From gap analysis: affected components, dependencies, risks]
   
   ### Affected Capabilities
   - **entity-resolution**: [impact]
   - **gt-api**: [impact]
   - **cli**: [impact]
   
   ### Dependencies
   - [dependency 1] — [why]
   - [dependency 2] — [why]
   
   ### Breaking Changes
   - [if any, describe impact]
   
   ### Risk Assessment
   - **Low Risk**: [items]
   - **Medium Risk**: [items]
   - **High Risk**: [items, mitigation]
   
   ## Success Criteria
   
   [From intake: acceptance criteria]
   
   - [ ] [criterion 1]
   - [ ] [criterion 2]
   - [ ] [criterion 3]
   ```

4. **Draft `tasks.md`** with implementation checklist:

   ```markdown
   # Implementation Tasks: [Feature Name]
   
   ## Phase 1: Core Features
   
   - [ ] Design: [architecture/schema decisions]
   - [ ] Implement: [main component]
     - [ ] Subtask: [specific code change]
     - [ ] Subtask: [specific code change]
   - [ ] Test: [unit/integration tests]
   - [ ] Review: Code review + approval
   
   ## Phase 2: Integration
   
   - [ ] API: Add HTTP endpoint (if needed)
   - [ ] CLI: Add command (if needed)
   - [ ] Docs: Update README + API docs
   - [ ] Review: [second round of review]
   
   ## Validation
   
   - [ ] All acceptance criteria met
   - [ ] No regressions in existing features
   - [ ] Performance benchmarks met (if applicable)
   - [ ] Deploy to staging environment
   ```

5. **Draft `design.md`** (if architectural changes needed):

   [Based on gap analysis architectural impacts]

   ```markdown
   # Design: [Feature Name]
   
   ## Architecture Overview
   
   [Diagram or description of new/modified components]
   
   ## Component Details
   
   ### Component 1: [name]
   - **Purpose**: [what it does]
   - **Interface**: [API/methods]
   - **Implementation**: [high-level approach]
   - **Testing Strategy**: [how to verify it works]
   
   ## Data Model Changes
   
   [If schema changes needed, describe]
   
   ## Integration Points
   
   [How does this fit with existing system?]
   ```

6. **Draft spec deltas** for affected capabilities:

   For each affected capability in the gap analysis, create or update:
   - `openspec/changes/<change-id>/specs/<capability>/spec.md`

   Use OpenSpec delta format:

   ```markdown
   # Spec Delta: [Capability Name]
   
   ## ADDED Requirements
   
   ### Requirement: [short name]
   #### Scenario:
   [Scenario description with inputs/outputs]
   
   **Acceptance Criteria**:
   - [criterion]
   
   ---
   
   ## MODIFIED Requirements
   
   ### Requirement: [short name] (changed behavior)
   #### Scenario:
   [Updated scenario]
   
   ---
   
   ## REMOVED Requirements
   
   ### Requirement: [short name]
   [Why it's being removed]
   ```

7. **Validation**:
   - Run `openspec validate <change-id> --strict --no-interactive`
   - Fix any errors (missing fields, invalid format, ID conflicts)
   - Ensure all files are created and valid

8. **Output & Handoff**:
   - Display summary of generated files
   - Show validation report
   - Present to user for approval:
     - ✅ Approve as-is → Ready for PR
     - 🔧 Request changes → Mark issues, iterate
     - ↩️ Start over → Begin requirements-intake again

### Generated File Structure

```
openspec/changes/<change-id>/
├── proposal.md            # Why/What/Decisions/Impacts
├── tasks.md               # Implementation checklist
├── design.md              # (optional) Detailed architecture
└── specs/                 # Spec deltas per affected capability
    ├── entity-resolution/spec.md
    ├── gt-api/spec.md
    └── ...
```

## Notes

- **Automation**: Files are auto-generated from structured inputs. Some content (decisions, rationale) may need human refinement.
- **Templates**: Use existing finalized specs in `openspec/specs/*/spec.md` as format references.
- **Validation**: `openspec validate` catches format and structure errors. Logical/content validation is human responsibility.
- **Iterative**: If user requests changes, regenerate affected files (don't manually edit if possible—instead, update intake/gaps/examples and regenerate).
- **Config**: Respect [openspec/project.md](../../../openspec/project.md) constraints (e.g., entity types, API versioning).

## Example: Generated Proposal (Simplified)

**Input**: Intake + Gaps + Examples for "unified search" feature

**Generated `proposal.md`**:
```markdown
# Proposal: Add Unified Search Across Entity Types

**ID**: `add-unified-search`
**Status**: Proposed
**Date**: 2026-05-22

## Why

**Problem**: Searching for information requires knowing the entity type upfront (person, event, task, etc.), slowing discovery.

**Pain Points**:
- Forgetting where I filed something
- Context-switching between entity type searches
- Slow multi-step search process

**Business Goal**: Enable rapid knowledge discovery across the entire note system

## What

**Scope**: Multi-type full-text search with keyword autocomplete and relevance ranking

**Out of Scope**:
- Real-time indexing (batch OK)
- Multi-language support
- Searching relation metadata

## Desired Behavior

### Example: Search across entity types
User types 'Denver Public Works' and sees person, meeting, org, and issue results.

## Key Decisions

| Decision | Rationale | Alternatives |
|---|---|---|
| In-memory search index | Simplicity; fast for < 10K entities | External (Elasticsearch, Solr) |
| Batch index updates | Simpler than real-time | Real-time index on every write |

## Success Criteria
- [ ] Find any entity by keyword in < 100ms
- [ ] Handles common typos (fuzzy matching)
- [ ] Ranks exact matches first
```

**Generated `tasks.md`**:
```markdown
# Implementation Tasks: Add Unified Search

## Phase 1: Search Infrastructure
- [ ] Add search index module (in-memory)
- [ ] Index all note fields on startup
- [ ] Implement ranking algorithm
  - [ ] Exact match scores highest
  - [ ] Fuzzy match scores lower
  - [ ] Most recently updated ranks higher

## Phase 2: CLI/API
- [ ] Add `gt search --all` flag
- [ ] Add `/api/v1/search/all` endpoint
- [ ] Add autocomplete endpoint (optional)

## Validation
- [ ] Search latency < 100ms for 1000 entities
- [ ] Fuzzy matching finds typos
- [ ] Exact matches rank first
```

## Integration

This skill is the **final step** in the requirements-to-spec orchestrator workflow:

```
[requirements-intake]
  ↓
[capability-gap-analysis]
  ↓
[example-extraction]
  ↓
[this skill: proposal-generator]
  ↓
outputs → OpenSpec proposal ready for approval/merge
```

## Related Skills

- **Skill 1**: [requirements-intake](../requirements-intake/SKILL.md) — Produces intake JSON
- **Skill 2**: [capability-gap-analysis](../capability-gap-analysis/SKILL.md) — Produces gap analysis
- **Skill 3**: [example-extraction](../example-extraction/SKILL.md) — Produces normalized examples
- **Orchestrator**: [requirements-to-spec-orchestrator](../requirements-to-spec-orchestrator/SKILL.md) — Chains all 4 skills
- **Related**: [openspec-work](../openspec-work/SKILL.md) (existing) — Implements approved proposals

