## 0. Shape the proposal (current — planning only)

- [x] 0.1 Preserve source prompt and scaffold draft change (iteration 1)
- [ ] 0.2 Resolve open questions in `notes.md` (all but Q8 answered/proposed by it.3)
- [x] 0.2a Draft the test-tag grammar and scenario ID format (D5, D9) → `identifiers.md` (proposed)
- [ ] 0.2b Define the core/repo portability check (D1)
- [ ] 0.3 Time-boxed vocabulary evaluation: OSLC RM/QM/CM, DOAP, PROV-O fit (D2)
- [ ] 0.4 Accept/adjust remaining open decisions (D2–D4, D6, D8–D12) in `design.md`
- [ ] 0.5 Draft the SDLC ontology term list (classes + properties) with
      definitions and examples from this repo
- [x] 0.6 Hand-author a small worked example: one existing `print-lineage`
      requirement → scenarios → tests → code units → diagram, as Turtle, to
      validate the model before writing tooling → `examples/` (it.3)
- [ ] 0.7 Finalize user stories and acceptance outcomes; mirror as spec scenarios
- [ ] 0.8 Confirm phasing and whether Phases 1+ become separate changes
- [ ] 0.9 Write `effort.md` estimate
- [ ] 0.G `openspec validate add-appgraph-foundation --strict --no-interactive`
      passes; rubber-duck review; status → `proposed`

## 1. Ontology and storage foundation (STUB)

- [ ] 1.1 SDLC ontology Turtle file + ontology-validation coverage
- [ ] 1.2 Repo config (`appgraph/appgraph.toml`) and directory layout (authored / cache)
- [ ] 1.2a Portability check: core has no repo-specific references; core tests use a fixture repo
- [ ] 1.3 Core SHACL shapes
- [ ] 1.4 Package skeleton and `appgraph build` / `validate`

## 2. Traceability extractors and queries (STUB — may split)

- [ ] 2.1 OpenSpec extractor (specs, changes, archive)
- [ ] 2.2 Code-unit extractor (Python, TypeScript)
- [ ] 2.3 Test extractor + trace annotation convention
- [ ] 2.4 Named queries: `trace`, `impact`, `gaps`

## 3. Agent integration (STUB)

- [ ] 3.1 Skills (Claude Code + Copilot): query/trace/impact usage; formalize-ask workflow
- [ ] 3.1a Test-authoring skill: add `appgraph: verifies` tags when creating tests
- [ ] 3.1b Skill distribution/sync between `.claude/skills/` and `.github/skills/` (D11)
- [ ] 3.2 Hooks / CI step to rebuild + validate
- [ ] 3.3 Instructions updates (AGENTS.md / CLAUDE.md pointers)

## 4. Diagrams (STUB — Phase 2)

## 5. Delivery history (STUB — Phase 3)

## 6. Deployment artifacts (STUB — Phase 4)
