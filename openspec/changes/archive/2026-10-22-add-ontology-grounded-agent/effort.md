# Level of Effort: Add Ontology-Grounded Lineage Agent

## Estimated

**T-shirt size:** Large  
**Estimated time:** 4-6 focused development days

### Basis for estimate

- **Scope:** Crosses ontology ownership, Python packaging, application
  dependencies, typed semantic mapping, safe query helpers, LangGraph tools,
  FastAPI response models, React chat rendering, documentation, and tests.
- **Dependencies/architecture:** Adds RDFLib to the app, packages the canonical
  Turtle source, introduces a new in-process VKG pattern, and coordinates a
  stable evidence contract with deferred session-memory work.
- **Sequencing:** Contract and packaged-resource work precede mapping
  validation; validation precedes tools; tool behavior precedes agent/API/UI
  wiring; the full UAT suite precedes PR delivery. Query/helper and frontend
  implementation can be parallelized after their shared contracts land.

## Actual

_Fill in continually as each top-level `tasks.md` section is completed._

| Section | Task(s) | Estimate | Work time | Effort vs. estimate | Token/tool usage (if observable) | Notes |
|---|---|---:|---:|---:|---|---|
| 0. Start | 0.1-0.G | 0.25d | 0.25d | On estimate | Not observable | Worktree: `wt-add-ontology-grounded-agent`; branch: `copilot/add-ontology-grounded-agent`; backend and frontend dependencies installed. |
| 1. Finalize semantic contract | 1.1-1.G | 0.75d | Not observable | Not observable | Not observable | Mapping-owned constants, complete ledger, endpoint-qualified mappings, normalizations, evidence handoff, focused tests, and user-story/sequence review completed. |
| 2. Package and validate ontology | 2.1-2.G | 0.75d | Not observable | Not observable | Not observable | Canonical resource, dependency lock, loader, Docker delivery, validator guidance, and resource tests completed; production image loaded the packaged ontology. |
| 3. Semantic mapping layer | 3.1-3.G | 1.0d | Not observable | Not observable | Not observable | Added deterministic RDF/runtime/metadata/state drift validation and generated semantic context; API initialization disables only chat when validation fails. |
| 4. Safe queries and tools | 4.1-4.G | 0.75d | Not observable | Not observable | Not observable | Added fixed read-only entity resolution, semantic explanations, SQLite query helpers, six agent tools, concrete evidence, disambiguation, structural-error handling, and direct no-mutation coverage. |
| 5. Agent, API, and UI integration | 5.1-5.G | 0.75d | Not observable | Not observable | Not observable | Preserved legacy source-list tool output while aggregating typed semantic evidence; added reply-scoped evidence rendering and documented the versioned session-memory handoff. |
| 6. Verify acceptance suite | 6.1-6.G | 0.5d | Not observable | Not observable | Not observable | Added a reusable six-question SQLite UAT seed and deterministic mocked-agent/API acceptance suite, an opt-in credential-gated live-agent smoke test, and repository UAT documentation with Mermaid flows and source links; full release checks passed and the live smoke skipped without explicit credentials. |
| 7. Run branch-built UAT | 7.1-7.G | 0.5d | Not observable | Not observable | Not observable | Named Docker `uat` target, secret-safe helper, and UAT guide completed. Recorded helper runs: deterministic 7 passed; explicitly authorized live smoke 1 passed. Recorded image inspection found no sensitive environment-name or credential-identifier matches. |
| 8. Deliver through review | 8.1-8.G | 0.25d | Not observable | Not observable | Not observable | Delivered PR #35 feedback: whitespace-safe UAT preflight, per-CAD provenance evidence, domain/range validation with union and subclass support, and CI Python 3.14. Scoped local validation and all current PR checks passed. |
| **Total actual** | 0-8 | 5.5d | **Not observable** | **Not observable** | **Not observable** | All phase effort is not observable. |

**Variance vs. estimate:** Not observable.
**Root cause (if variance > ~25%):** Not observable.
