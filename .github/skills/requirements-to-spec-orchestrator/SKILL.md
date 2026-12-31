---
name: requirements-to-spec-orchestrator
description: End-to-end orchestration of requirements collection → OpenSpec proposal generation
category: spec-driven-development
tags:
  - openspec
  - requirements-gathering
  - workflow-orchestration
  - proposal-generation
applyTo: []
---

# Skill: Requirements-to-Spec Orchestrator

End-to-end workflow orchestration that guides you from a free-form feature idea to a complete, validated OpenSpec proposal. This skill chains the four requirements-to-spec skills in sequence, collecting input at each stage and producing a ready-to-review proposal.

## Overview

This is the **main entry point** for the requirements-to-spec system. You describe a feature idea (roughly), and this orchestrator:

1. **Runs Skill 1** (requirements-intake) — Interactive interview to capture structured requirements
2. **Runs Skill 2** (capability-gap-analysis) — Maps desired features to existing capabilities
3. **Runs Skill 3** (example-extraction) — Normalizes examples into standard formats
4. **Runs Skill 4** (proposal-generator) — Generates OpenSpec proposal artifacts
5. **Asks for approval** — User can approve, request changes, or start over

Output: A complete `openspec/changes/<id>/` directory with `proposal.md`, `tasks.md`, `design.md`, and spec deltas—ready for submission or implementation.

## Trigger

Use this skill when you want to **create a new OpenSpec proposal** from a feature idea.

**Suggested phrases** (to use in chat):
- "Help me create a feature proposal"
- "I want to brainstorm a new feature and turn it into a spec"
- "Let's define a new capability for gt-tools"
- "Create an OpenSpec proposal for my feature idea"
- "I have a feature idea; let's turn it into a proposal"

**When to use**:
- You have a **rough idea** for a feature (doesn't need to be fully defined)
- You want **structured help** turning that idea into a proposal
- You're ready to **formalize and discuss** the feature

**When NOT to use**:
- Implementing an already-approved proposal (use `openspec-work` skill instead)
- Quick bug fixes or docs updates (skip proposal step)
- Questions about existing features (read docs or ask directly)

## Workflow

### Stage 1: Initiation

User provides:
- **Free-form description** of the feature (can be rough, fuzzy, incomplete)
- **Project context** (what does it affect? which entity types? API vs CLI?)

Orchestrator:
- Reviews `openspec/project.md` for project context
- Scans `openspec/changes/` and `openspec/specs/` to check for related work
- Warns if similar proposals exist (avoid duplication)
- Confirms user is ready to proceed

### Stage 2: Requirements Intake (Skill 1)

Orchestrator runs [requirements-intake](../requirements-intake/SKILL.md):
- Interactive Q&A: motivation, scope, users, examples, success criteria, exclusions
- Collects structured JSON in `.github/temp/requirement-<id>.json`
- User can pause/resume or clarify any response

**Output**: Structured intake JSON

### Stage 3: Gap Analysis (Skill 2)

Orchestrator runs [capability-gap-analysis](../capability-gap-analysis/SKILL.md):
- Scans gt-tools codebase + OpenSpec specs
- Builds capability matrix (Existing/Partial/New/Out-of-scope/Breaking)
- Identifies critical gaps and dependencies
- Assesses effort and risk

**Output**: Gap analysis JSON + markdown report

**User involvement**: Review report, confirm findings, or request adjustments

### Stage 4: Example Extraction (Skill 3)

Orchestrator runs [example-extraction](../example-extraction/SKILL.md):
- Normalizes user examples into structured formats
- User stories, workflows, API/CLI samples, scenarios
- Cross-references to capability gaps
- Consolidates acceptance criteria

**Output**: Examples JSON + markdown document

**User involvement**: Review examples, confirm they're accurate, or request rewording

### Stage 5: Summary & Confirmation

Orchestrator presents:
- **Summary**: Intake + Gaps + Examples overview
- **Recommendation**: "Ready for proposal" or "Needs clarification" with specific questions
- **Next step**: Confirm user wants to proceed with proposal generation

**User choice**:
- ✅ **Proceed** → Stage 6 (Proposal Generation)
- 🔧 **Request changes** → Re-interview specific question(s) or ask follow-ups
- ↩️ **Cancel** → Stop; can restart anytime with same narrative

### Stage 6: Proposal Generation (Skill 4)

Orchestrator runs [proposal-generator](../proposal-generator/SKILL.md):
- Generates unique `change-id` (verb-led, kebab-case)
- Creates `openspec/changes/<change-id>/` directory
- Generates `proposal.md`, `tasks.md`, `design.md` (if needed), spec deltas
- Validates with `openspec validate`
- Displays validation report

**Output**: Complete OpenSpec proposal scaffold

### Stage 7: Approval & Handoff

Orchestrator presents generated files and asks:

- ✅ **Approve as-is** → "Your proposal is ready! Next: create worktree, push branch, open PR to `dev`."
- 🔧 **Request specific changes** → Ask which files need revision; offer re-generation or manual editing guidance
- ⚠️ **Request clarification** → Ask follow-up questions; run relevant skill again
- ↩️ **Start over** → Delete generated files, return to Stage 2

## High-Level Flow Diagram

```
┌─────────────────────────────┐
│  User: Feature Idea         │ (free-form narrative)
└──────────────┬──────────────┘
               │
               ▼
┌──────────────────────────────────────────┐
│  Stage 1: Check for duplicates           │
│  Review existing proposals               │
└──────────────┬───────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────┐
│  [Skill 1] Requirements Intake           │
│  Interactive Q&A → Structured JSON       │
└──────────────┬───────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────┐
│  [Skill 2] Capability Gap Analysis       │
│  Scan codebase → Capability Matrix       │
└──────────────┬───────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────┐
│  [Skill 3] Example Extraction            │
│  Normalize examples → Structured formats │
└──────────────┬───────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────┐
│  Stage 5: Summary & User Confirmation    │
│  Review intake + gaps + examples         │
└──────────────┬───────────────────────────┘
               │
        ┌──────┴──────┐
        │             │
    (proceed)     (changes/cancel)
        │             │
        ▼             ▼
┌──────────────┐  ↺ (re-run skills)
│ [Skill 4]    │
│ Proposal     │
│ Generator    │
└──────┬───────┘
       │
       ▼
┌──────────────────────────────────────────┐
│  Stage 7: Approval & Handoff             │
│  Review generated files → approve        │
│  openspec/changes/<id>/ → ready for PR   │
└──────────────────────────────────────────┘
```

## Output & Next Steps

**On approval**, orchestrator outputs:

```
✅ Proposal Generated Successfully

📁 Location: openspec/changes/add-unified-search/
   ├── proposal.md
   ├── tasks.md
   ├── design.md
   └── specs/
       ├── entity-resolution/spec.md
       └── gt-api/spec.md

✓ Validation Passed

Next Steps:
1. Review proposal files if needed
2. Create git worktree:
   git worktree add -b copilot/add-unified-search ../add-unified-search-wt origin/dev
3. Commit proposal:
   git add openspec/changes/add-unified-search/
   git commit -m "proposal: add unified search"
4. Push branch:
   git push origin copilot/add-unified-search
5. Create PR:
   gh pr create --base dev
```

**On request for changes**, orchestrator:
- Identifies which skill to re-run (requirements-intake for interview changes, proposal-generator for formatting)
- Preserves prior inputs to avoid re-doing already-settled decisions
- Re-generates affected outputs

## Configuration

This orchestrator uses existing project configuration:
- **LLM Provider/Model**: From `~/.config/gt/config.toml` (reused from review_agent)
- **Entity Types**: From `openspec/project.md` and `schema.py`
- **Existing Capabilities**: From `openspec/specs/` (finalized) and `openspec/changes/` (active proposals)

## Integration Points

- **Prerequisite**: Skills 1–4 must be fully implemented (see their SKILL.md files)
- **Entry point**: Trigger via chat (mentioned above) or manual skill invocation
- **Outputs**: `openspec/changes/<id>/` → ready for PR workflow
- **Follow-up**: After approval, use `openspec-work` skill to implement the proposal

## Notes

- **Automation**: Each skill is automated; user interaction is at decision gates (confirmation, changes, approval)
- **Restoration**: If interrupted, you can restart from the same narrative (intake JSON is saved)
- **Time**: Full workflow takes 10–20 minutes depending on complexity
- **Iterative**: Expect 1–2 rounds of clarifications/changes before proposal is approved
- **Validation**: `openspec validate` catches structural errors; logical/content validation is human responsibility

## Error Handling

If validation fails:
- Show specific error message and which file is problematic
- Offer guidance: "The `proposal.md` is missing the 'Success Criteria' section"
- Allow user to:
  - Regenerate all files (if core issue with intake/gaps)
  - Manually fix specific files (for formatting/typo issues)
  - Re-run specific skills (for content issues)

## Related Skills

- **Skill 1**: [requirements-intake](../requirements-intake/SKILL.md) — Interactive interview
- **Skill 2**: [capability-gap-analysis](../capability-gap-analysis/SKILL.md) — Gap analysis
- **Skill 3**: [example-extraction](../example-extraction/SKILL.md) — Example normalization
- **Skill 4**: [proposal-generator](../proposal-generator/SKILL.md) — Proposal scaffolding
- **Existing**: [openspec-work](../openspec-work/SKILL.md) — Implement approved proposals

