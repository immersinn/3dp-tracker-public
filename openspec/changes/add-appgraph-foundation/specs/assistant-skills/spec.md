## ADDED Requirements

<!-- DRAFT iteration 1: skill set and hook placement are open (D7, D8). -->

### Requirement: AppGraph Agent Skills

The repository SHALL provide agent skills that instruct coding agents to
query AppGraph for trace and impact context before changing behavior, and to
formalize user requests as validated AppGraph patches.

#### Scenario: Agent checks impact before editing

- **WHEN** an agent plans a change to a source file using the AppGraph skill
- **THEN** it runs the impact query and reports affected requirements and tests

### Requirement: AppGraph Freshness Automation

The repository SHALL rebuild and validate AppGraph automatically in CI, and
MAY provide local agent hooks that do the same after edits.

#### Scenario: CI detects a stale or invalid graph

- **WHEN** a PR changes specs, source, or tests
- **THEN** CI rebuilds the derived graph and fails on validation errors

### Requirement: Trace-Tagged Test Authoring

The repository SHALL provide a test-authoring skill and agent instructions
for Claude Code and GitHub Copilot that require agents to add an
`appgraph: verifies` tag naming the verified scenario whenever they create or
substantially rewrite a test.

#### Scenario: Agent creates a new test

- **WHEN** an agent writes a new test for a spec scenario
- **THEN** the test carries an `appgraph: verifies` tag with a valid
  scenario ID and `appgraph validate` reports no tag errors
