---
name: example-extraction
description: Parse and normalize user examples into structured formats (user stories, workflows, API samples, scenarios)
category: spec-driven-development
tags:
  - openspec
  - requirements-gathering
  - examples
  - normalization
applyTo: []
---

# Skill: Example Extraction

Parse raw user examples from the requirements-intake interview and normalize them into structured, reusable formats. This skill transforms messy examples into clean artifacts that can be embedded in OpenSpec proposals and used for acceptance testing.

## Overview

Users often describe desired behavior in **different styles**—sometimes as workflow steps, sometimes as API calls, sometimes as narratives. This skill reads those raw examples and normalizes them into a consistent format:

- **User Stories** — "As a [role], I want [action], so that [outcome]"
- **Workflows** — Numbered steps with decision points and actors
- **API/CLI Samples** — Input → Output with description
- **Scenarios** — Narrative use-cases with context and expected behavior

Each normalized example includes:
- **Example ID** — Unique reference
- **Original text** — What the user said
- **Structured form** — Normalized format
- **Gap cross-reference** — Which capability gaps does this example illustrate?
- **Acceptance criteria** — How to know this example is satisfied

## Trigger

Use this skill when:
- You have completed a **requirements-intake** interview with example responses
- You want to extract and structure examples for a proposal
- Part of the **requirements-to-spec-orchestrator** workflow (automatic)

## Workflow

### Setup

Before running this skill, ensure:
- You have the **structured intake JSON** from requirements-intake (includes `desired_behaviors` array)
- You have the **gap analysis report** (optional but helpful for cross-referencing)
- You've read [openspec/specs/](../../../openspec/specs/) to see example formats in finalized specs

### Execution

1. **Load desired behaviors** from intake JSON
2. **For each example**, identify its type:
   - **User story** — Starts with "As a", "I want", "so that"
   - **Workflow** — Numbered steps, decision points ("if...then"), actors
   - **API/CLI sample** — Input/output format, command or function call
   - **Narrative** — Story-like description of a use case or scenario
3. **Normalize each example**:

   **User Story** → Ensure format:
   ```
   As a [persona/role],
   I want [action/capability],
   so that [outcome/benefit].
   
   Acceptance criteria:
   - [criterion 1]
   - [criterion 2]
   ```

   **Workflow** → Ensure format:
   ```
   Steps:
   1. [Actor] [action]
   2. [Actor] [action]
   3. [Decision point] If [condition], then [action], else [action]
   4. ...
   
   Preconditions: [...]
   Postconditions: [...]
   ```

   **API/CLI Sample** → Ensure format:
   ```
   Command/Endpoint: [name]
   Input:
   - [param]: [value] ([type])
   - ...
   
   Output:
   [sample response]
   
   Description: [what this does]
   ```

   **Scenario** → Ensure format:
   ```
   Title: [short title]
   
   Context: [setup, actors, preconditions]
   
   Action: [what the user does step-by-step]
   
   Expected outcome: [what happens]
   ```

4. **Cross-reference gaps**:
   - For each example, note which capability gaps it illustrates
   - Example: "Search example #1 illustrates the 'multi-type search index' gap"
5. **Extract acceptance criteria**:
   - From examples, infer measurable acceptance criteria
   - Example: "User can find a person by searching 'Denver Public Works' and results appear in < 100ms"
6. **Group examples by category**:
   - Organize by feature component (e.g., "Search Examples", "Review Examples")

### Output Structure

```json
{
  "id": "examples-<timestamp>",
  "intake_id": "req-...",
  "total_examples": 3,
  "examples": [
    {
      "id": "ex-001",
      "original_text": "User types 'Denver Public Works' in search box; results show person, meeting, org, and issue",
      "type": "narrative",
      "normalized": {
        "title": "Search across entity types",
        "context": "User is searching for information about a recent discussion with Denver Public Works",
        "action": "Type 'Denver Public Works' in the search box and press Enter",
        "expected_outcome": "Results show 4+ entities (person, meeting, org, issue) with snippet and type label, ranked by relevance",
        "acceptance_criteria": [
          "Results appear in < 100ms",
          "All matching entities are returned",
          "Each result shows type label (person, meeting, org, issue)"
        ]
      },
      "maps_to_gaps": ["multi-type-search-index", "result-ranking"],
      "feature_component": "unified-search"
    },
    {
      "id": "ex-002",
      "original_text": "gt search --all 'funding'",
      "type": "cli-sample",
      "normalized": {
        "command": "gt search --all",
        "parameters": [
          {
            "name": "query",
            "value": "funding",
            "type": "string",
            "required": true
          },
          {
            "name": "--all",
            "description": "Search across all entity types",
            "type": "flag",
            "required": false
          }
        ],
        "sample_output": "person: John Doe (funding committee member)\nmeeting: 2026-05-10 (funding discussion)\ntask: Draft funding proposal\nissue: No funding for cleanup event",
        "description": "Search for 'funding' across all entity types, not just one"
      },
      "maps_to_gaps": ["multi-type-search-index", "cli-option-support"],
      "feature_component": "unified-search"
    }
  ],
  "grouped_by_feature": {
    "unified-search": [
      "ex-001",
      "ex-002"
    ]
  },
  "acceptance_criteria_summary": [
    "Multi-type search returns results in < 100ms",
    "Type labels clearly indicate entity type",
    "Ranking prioritizes exact matches",
    "CLI flag `--all` enables multi-type search"
  ],
  "timestamp": "ISO-8601"
}
```

### Markdown Output

Also generate a human-readable examples document:

```markdown
# Examples: [Feature Name]

## Example 1: Search across entity types
**Type**: Narrative

**Context**: User is searching for information about Denver Public Works

**Action**: Type 'Denver Public Works' in search box and press Enter

**Expected Outcome**:
- Results show person, meeting, org, and issue
- Each result shows type label
- Results appear in < 100ms

**Acceptance Criteria**:
- ✓ All matching entities returned
- ✓ Type labels visible
- ✓ Response time < 100ms

---

## Example 2: CLI search with --all flag
**Type**: CLI Sample

**Command**: `gt search --all 'funding'`

**Sample Output**:
```
person: John Doe (funding committee member)
meeting: 2026-05-10 (funding discussion)
task: Draft funding proposal
issue: No funding for cleanup event
```

---

## Acceptance Criteria (Consolidated)
- Multi-type search returns results in < 100ms
- Type labels visible on all results
- Ranking prioritizes exact matches
- CLI flag `--all` enables multi-type search
```

## Notes

- **Flexibility**: Users may provide examples in any style. This skill normalizes them.
- **Inference**: If a user provides a vague example, use context clues and ask clarifying follow-ups to infer the intended structure.
- **Reusability**: Normalized examples are embedded in OpenSpec proposals and can be reused in acceptance testing.
- **Ambiguity**: If an example can fit multiple categories, pick the most specific one (e.g., "API sample" over "narrative").
- **Completeness**: Ensure each normalized example includes acceptance criteria—this is critical for implementation.

## Example: Parsing a Raw Example

**Raw user input**:
> When I search for 'broken sidewalk', I want to see the GitHub issue, the notes about location, and any related tasks. Not sure how to describe this technically, but it should be fast and show all of them together.

**Parsed as Narrative** →
```
Title: Find related entities by searching for a problem
Context: User remembers a keyword about an issue but doesn't know which entity type to search
Action: Type 'broken sidewalk' in search box
Expected outcome: Issue, notes, and tasks all appear, ranked by relevance
Acceptance criteria:
- Results in < 100ms
- All related entities shown
- Results are clearly related (same keyword match or linked)
```

## Integration

This skill is part of the **requirements-to-spec orchestrator workflow**:

```
[requirements-intake] (outputs structured JSON with desired_behaviors)
  ↓
[this skill: example-extraction] (outputs normalized examples)
  ↓
→ [proposal-generator] (embeds examples in OpenSpec proposal)
```

Can also be run standalone if you want to extract examples from an existing narrative without generating a full proposal.

## Related Skills

- **Skill 1**: [requirements-intake](../requirements-intake/SKILL.md) — Produces the input with raw examples
- **Skill 2**: [capability-gap-analysis](../capability-gap-analysis/SKILL.md) — Identifies which gaps each example illustrates
- **Skill 4**: [proposal-generator](../proposal-generator/SKILL.md) — Embeds examples in OpenSpec proposal
- **Orchestrator**: [requirements-to-spec-orchestrator](../requirements-to-spec-orchestrator/SKILL.md) — Chains all 4 skills

