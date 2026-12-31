---
name: requirements-intake
description: Interactive interview to capture structured feature requirements from free-form narrative
category: spec-driven-development
tags:
  - openspec
  - requirements-gathering
  - feature-planning
applyTo: []
---

# Skill: Requirements Intake

Capture structured feature requirements through guided, conversational interview questions. This skill transforms free-form narrative into a structured JSON that feeds downstream analysis (gap analysis, example extraction, proposal generation).

## Overview

When you have a feature idea but it's still fuzzy or incomplete, this skill guides you through a series of clarifying questions to extract:

- **What**: The core feature or capability
- **Why**: The problem it solves, motivation, and business context
- **Who**: Personas, user roles, and stakeholder context
- **Examples**: Concrete use cases and workflows
- **Success**: Acceptance criteria and measurable outcomes
- **Boundaries**: What's explicitly out of scope

The interview is **conversational and step-by-step**—you answer each question fully, and the agent prompts the next one. All responses are collected into structured JSON for downstream processing.

## Trigger

Use this skill when:
- You have a feature idea but haven't defined it formally
- You want to clarify a vague requirement before proposing it
- You're starting the requirements-to-spec workflow (triggered automatically by the orchestrator)

Example phrases:
- "Help me interview my requirements"
- "I have a feature idea I want to flesh out"
- "Let's define this feature more clearly"

## Workflow

### Setup

Before running the interview, ensure:
- You have a **free-form description** of the feature (even if rough or incomplete)
- You've reviewed [openspec/project.md](../../../openspec/project.md) to understand the project context
- You know the **target audience** (just you? team? community?)

### Execution

1. **Present the initial narrative** (provided by user or orchestrator)
2. **Ask Question 1: Motivation & Problem** — "What problem does this solve? Why is it needed?"
   - Listen for: pain point, user frustration, missing capability, business goal
   - Follow up if unclear: "Can you give me a specific example of when you run into this?"
3. **Ask Question 2: Scope & Definition** — "In one sentence, what is this feature?"
   - Listen for: clear, bounded description without implementation details
   - Follow up: "What does it NOT do?" (to understand boundaries)
4. **Ask Question 3: Users & Contexts** — "Who uses this and when? Describe 2–3 scenarios."
   - Listen for: personas, timing, frequency, dependencies
   - Note each scenario separately for later example extraction
5. **Ask Question 4: Desired Behavior** — "Give me 2–3 concrete examples of what you want to do. What would the interaction look like?"
   - Listen for: user stories, workflows, API calls, CLI commands, or UI interactions
   - Ask for specificity: "What's the input? What's the output?"
6. **Ask Question 5: Success Criteria** — "How do you know this is successful? What does done look like?"
   - Listen for: measurable outcomes, acceptance criteria, metrics
   - Examples: "I can search across 5 entity types", "Resolves 80% of duplicates", "Runs in under 2 seconds"
7. **Ask Question 6: Out of Scope** — "What's explicitly NOT part of this? What should we exclude?"
   - Listen for: boundary-setting, related features that are separate, performance targets
   - Examples: "We're not handling real-time sync", "This is read-only, not write", "Not for external APIs"

### Structuring Responses

As you answer, the agent collects structured data:

```json
{
  "id": "req-<timestamp>",
  "narrative": "user's original free-form description",
  "motivation": {
    "problem_statement": "...",
    "pain_points": ["...", "..."],
    "business_goal": "..."
  },
  "scope": {
    "one_line": "...",
    "out_of_scope": ["...", "..."]
  },
  "users_and_contexts": [
    {
      "persona": "...",
      "scenario": "...",
      "frequency": "...",
      "dependencies": ["..."]
    }
  ],
  "desired_behaviors": [
    {
      "example": "...",
      "input": "...",
      "output": "...",
      "type": "user-story | workflow | api-sample | narrative"
    }
  ],
  "success_criteria": [
    "...",
    "..."
  ],
  "explicit_exclusions": [
    "..."
  ],
  "timestamp": "ISO-8601",
  "notes": "any follow-up insights or clarifications"
}
```

### Output

1. **Structured JSON** — Saved as `.github/temp/requirement-<id>.json`
2. **Interview Summary** — Markdown recap of responses for user confirmation
3. **Next Steps** — Indicate that output is ready for Skill 2 (Capability Gap Analysis) or Skill 3 (Example Extraction)

## Notes

- **Interview tone**: Conversational, non-judgmental. Goal is clarity, not gatekeeping.
- **Follow-ups**: If an answer is vague, ask a concrete follow-up ("Can you give me an example?").
- **Timing**: Expect 5–10 minutes for full interview. Can be paused and resumed.
- **JSON output**: Used by downstream skills; format is fixed, but content is user-provided.
- **Validation**: No complex validation at this stage—capture what the user says. Gaps will be identified in later skills.
- **Flexibility**: User can say "skip this question" or "I'll come back to that"—mark as incomplete but continue.

## Example: Completed Interview

**Narrative (user input)**:
> I want a smarter way to search across all my notes. Right now I have to remember where I filed something—is it a person, a task, an event? I just want to type a keyword and find it.

**Interview Output (structured JSON)**:
```json
{
  "id": "req-20260522-001",
  "narrative": "I want a smarter way to search across all my notes...",
  "motivation": {
    "problem_statement": "Current search requires knowing entity type upfront",
    "pain_points": [
      "Forgetful about file location (person vs task)",
      "Inefficient context-switching between entity types",
      "Slow multi-step search process"
    ],
    "business_goal": "Enable rapid knowledge discovery across the entire system"
  },
  "scope": {
    "one_line": "Unified cross-entity full-text search with keyword autocomplete and relevance ranking",
    "out_of_scope": [
      "Real-time indexing (batch updates OK)",
      "Multi-language support",
      "Graph visualization from search results",
      "Searching within relation metadata"
    ]
  },
  "users_and_contexts": [
    {
      "persona": "Association organizer",
      "scenario": "Recall meeting details from 3 months ago by searching 'funding discussion'",
      "frequency": "Daily",
      "dependencies": ["Note content must be indexed", "Search index updated after `gt add` or `gt review`"]
    }
  ],
  "desired_behaviors": [
    {
      "example": "User types 'Denver Public Works' in search box; results show person (Denver PW email), meeting (discussion notes), org (contact info), and issue (sidewalk repair follow-up)",
      "input": "keyword: 'Denver Public Works'",
      "output": "ranked list of 5+ entities with snippets and type labels",
      "type": "api-sample"
    }
  ],
  "success_criteria": [
    "Can find any entity by keyword in < 100ms",
    "Handles typos (fuzzy matching)",
    "Ranks by relevance (exact match first)"
  ],
  "explicit_exclusions": [
    "Not searching comments or relation descriptions",
    "Not searching files outside data/notes/"
  ],
  "timestamp": "2026-05-22T10:30:00Z"
}
```

## Integration

This skill is typically run as **part of the requirements-to-spec orchestrator workflow**:

```
User provides narrative
  ↓
[this skill: requirements-intake]
  ↓
outputs structured JSON
  ↓
→ [next skill: capability-gap-analysis or example-extraction]
```

Can also be run **standalone** if you want to just interview a requirement without generating a proposal.

## Related Skills

- **Skill 2**: [capability-gap-analysis](../capability-gap-analysis/SKILL.md) — Analyzes interviews against existing capabilities
- **Skill 3**: [example-extraction](../example-extraction/SKILL.md) — Normalizes examples into standard formats
- **Skill 4**: [proposal-generator](../proposal-generator/SKILL.md) — Generates OpenSpec proposal
- **Orchestrator**: [requirements-to-spec-orchestrator](../requirements-to-spec-orchestrator/SKILL.md) — Chains all 4 skills

