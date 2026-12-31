---
status: proposed
change-id: add-ontology-grounded-agent
depends-on: add-lineage-agent-chat
---

# Change: Add Ontology-Grounded Lineage Agent

## Why

The current lineage agent knows node metadata fields and a hand-maintained
description of several edge paths, but it cannot authoritatively explain how a
printing-process ontology concept maps to application storage or choose a
domain-specific query path. This leaves the LLM to infer meaning from prompt
text and prevents users from asking grounded conceptual, planning, and
provenance questions.

## What Changes

- Move the printing-process ontology into `tools/print-lineage` package data,
  making the shipped Turtle document its single canonical source; remove the
  duplicate `docs/` copy and update all references and validators.
- Add RDFLib to the application dependency manifest and validate the packaged
  ontology when the agent semantic layer initializes.
- Introduce a typed in-process virtual knowledge graph (VKG) that maps ontology
  IRIs to runtime node/edge types, Pydantic metadata paths, normalized values,
  relationship directionality, and approved parameterized query handlers.
- Add the ontology state individual `:Planned` and map
  `Project.status = planned` to it; retain `:Pending` for generic process
  semantics and map `Project.status = complete` to `:Completed`.
- Add read-only semantic discovery, relationship explanation, material lookup,
  build-plan status, and provenance-trace tools. The agent MUST NOT create
  arbitrary SQL or SPARQL from model output.
- Preserve the existing node-only `sources` response field and add a separate
  typed evidence/path field, rendered in the Ask AI chat UI.
- Define the semantic evidence envelope that the separate
  `add-agent-session-memory` change will persist after this change is delivered.
- Add user-story query contracts and sequence diagrams so review can align on
  intent routing, approved tools, evidence, and observable outcomes before
  implementation.
- Add a reproducible branch-built Docker UAT runner that executes the approved
  deterministic suite from a dedicated test image, then requires a separately
  reported real-provider smoke result before its stage gate passes.
- Add a repository agent skill and guarded helper for deterministic and live
  UAT runs. The helper SHALL require an explicit canonical environment-file
  path for live execution and pass it only at container runtime.

## Impact

- **Affected specs:** `print-lineage`, `assistant-skills`
- **Affected backend:** application packaging/dependencies, ontology resource,
  semantic mapping and validation modules, safe query handlers, `agent.py`,
  `api.py`, and tests.
- **Affected frontend:** agent API types and the Ask AI response-evidence view.
- **Affected documentation/tooling:** ontology validation command references,
  repository UAT documentation links, a dedicated Docker UAT image target, and
  a repository agent skill/helper.
- **Compatibility:** `/agent/chat.sources` remains unchanged. The additive
  evidence field is backward compatible; no instance-data database migration
  is introduced.
- **Coordination:** `add-agent-session-memory` remains independent but must be
  detailed and implemented after the evidence envelope is stable.

## Non-Goals

- Agent-initiated writes or arbitrary LLM-authored SQL/SPARQL.
- Replacing SQLite/networkx, adding a graph database, or adding an agent
  sidecar service.
- OWL reasoning, SHACL validation, or storing new runtime instances for
  ontology-only future concepts such as assembly, personnel, or constraints.
- Implementing session persistence, authentication, streaming, or broad chat
  UX redesign.
- Adding provider credentials to Docker build arguments, image layers, source
  control, application runtime configuration, or CI.

## Approval Gate

Do not start implementation until this proposal is approved. Implementation
must use an isolated `copilot/*` or `feature/*` worktree from `origin/dev`,
then pass the phase gates in `tasks.md`, push, and open a PR to `dev`.
