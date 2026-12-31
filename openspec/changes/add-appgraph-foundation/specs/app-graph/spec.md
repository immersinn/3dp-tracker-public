## ADDED Requirements

<!-- DRAFT iteration 1: requirement names and wording are placeholders. -->

### Requirement: Layered AppGraph Ontology

The repository SHALL provide a project-agnostic application-engineering
ontology for SDLC artifacts and their relationships, aligned to PROV-O, that
can be combined with a project's domain ontology without modifying it.

#### Scenario: Domain concept referenced from a requirement

- **WHEN** an authored requirement links to a printing-process ontology term
- **THEN** the merged AppGraph validates and the link is queryable

### Requirement: Authored and Derived Graph Separation

AppGraph SHALL distinguish committed authored facts from derived facts that
are regenerated from repository sources, and SHALL rebuild derived facts
deterministically from the same repository revision.

#### Scenario: Rebuild is deterministic

- **WHEN** `appgraph build` runs twice on the same revision
- **THEN** the derived graphs are isomorphic

### Requirement: OpenSpec Ingestion

AppGraph SHALL derive requirement and scenario nodes from OpenSpec
specifications using stable identifiers based on capability and
requirement names.

#### Scenario: Spec requirement appears in the graph

- **WHEN** a spec contains a `### Requirement:` with `#### Scenario:` entries
- **THEN** the graph contains one requirement node linked to each scenario node

### Requirement: Traceability Validation

AppGraph SHALL validate the merged graph with SHACL shapes and report
traceability gaps, including requirements without scenarios and scenarios
without verifying tests.

#### Scenario: Unverified scenario reported

- **WHEN** a scenario has no `verifiedBy` link
- **THEN** `appgraph validate` reports it as a traceability gap

### Requirement: Trace and Impact Queries

AppGraph SHALL provide named, read-only trace and impact queries with
machine-readable output for agents.

#### Scenario: Impact of a changed file

- **WHEN** an agent runs `appgraph impact` with a changed source path
- **THEN** it receives the affected code units, tests, scenarios, and
  requirements as JSON

### Requirement: Validated Agent Write Path

Agent-proposed additions to the authored graph SHALL be expressed as Turtle
patches that pass AppGraph validation before they are committed.

#### Scenario: Invalid patch rejected

- **WHEN** an agent submits a patch that violates a SHACL shape
- **THEN** validation fails with the violating nodes and shapes listed

### Requirement: Portable Core Components

The core AppGraph components SHALL be packaged separately from
repository-specific content and SHALL NOT reference this repository's
packages, paths, or domain ontology; repository-specific behavior SHALL be
supplied only through repository configuration and files outside the core.

#### Scenario: Core runs against a fixture repository

- **WHEN** the core test suite runs
- **THEN** it builds and validates a graph for a fixture repository without
  any 3dp-tracker files present

#### Scenario: Repo-specific reference in core is rejected

- **WHEN** core source references a 3dp-tracker package, path, or domain term
- **THEN** the portability check fails

### Requirement: Inline Test Trace Tags

AppGraph SHALL extract language-neutral `appgraph: verifies <scenario-id>`
comment tags from test sources into explicit graph facts with file and line
provenance, and SHALL report tags that reference unknown scenarios.

#### Scenario: Tagged test becomes a graph fact

- **WHEN** a test is preceded by an `appgraph: verifies` tag for an existing
  scenario
- **THEN** the derived graph links that test to the scenario with its source
  location

#### Scenario: Tag references a missing scenario

- **WHEN** a tag names a scenario ID that does not exist
- **THEN** `appgraph validate` reports an error for that file and line
