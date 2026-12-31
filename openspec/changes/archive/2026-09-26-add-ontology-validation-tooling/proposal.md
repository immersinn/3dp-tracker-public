# Change: Add ontology validation tooling

## Why

The repository contains Turtle ontology documents but currently has no
lightweight, repeatable local validation environment. Agents and contributors
therefore cannot check syntax and basic RDF parsing without discovering or
installing ad hoc tooling each time.

## What Changes

- Add a repository-local `uv`-managed Python 3.13 virtual environment for
  documentation validation, separate from the application environment.
- Add a pinned dependency input for an RDF/Turtle parser and a script that
  validates one or more Turtle files.
- Add an `ontology-validation` agent skill documenting setup, validation use,
  and environment recreation steps.
- Validate `docs/printing-process-ontology-001.ttl` after correcting its
  Project/MakeTarget hierarchy and relationship semantics.
- Add a reasoner-free structural reference check to the validator that fails on
  terms referenced by structural axioms but never declared (amended 2026-09-25;
  see tasks.md section 5).

## Impact

- Affected specs: `assistant-skills`
- Affected files: root validation tooling, `.github/skills/`, and the printing
  process ontology.
- No changes to Docker images, backend/frontend application dependencies, or
  runtime behavior.

## Non-goals

- Add OWL reasoner consistency checking, SHACL validation, or ontology
  publication/deployment.
- Replace Docker-based application development environments.
- Modify the print-lineage storage schema or edge names.

## Open Decisions

- Use RDFLib parse validation as the initial validation level. Semantic OWL
  reasoning can be added later if the ontology grows beyond syntax and RDF
  graph validation needs.
- **Amended 2026-09-25:** parse validation alone proved insufficient. It
  reported the ontology as valid while five structural axioms referenced a
  class that had been renamed out of the document, because Turtle parsing does
  not check whether referenced terms are declared. A structural reference check
  is therefore in scope. Full OWL reasoning remains a non-goal: the remaining
  known defects that reasoning would catch (a domain-inheritance trap and
  over-strong `owl:inverseOf` assertions) are tracked as explicit ontology
  fixes in tasks.md section 5 rather than as a reasoning gate.