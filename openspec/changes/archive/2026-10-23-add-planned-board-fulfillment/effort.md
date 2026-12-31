# Level of Effort: Add Planned-Board Fulfillment Semantics

## Estimated

**T-shirt size:** Medium
**Estimated time:** 3-5 focused engineering days

### Basis for estimate

- **Scope:** packaged ontology and semantic mappings, derived fulfillment
  evaluator, two agent query surfaces, prompt routing, deterministic multi-turn
  UAT, Docker/live verification, and repository use-case documentation.
- **Dependencies/architecture:** no database migration or new dependency, but
  the ontology version and semantic contract must change together and preserve
  the existing evidence/session handoff.
- **Sequencing:** ontology contract precedes query implementation; query shape
  precedes agent routing; deterministic UAT and docs can proceed together
  after tool contracts stabilize.

## Actual

_Fill in continually as each top-level `tasks.md` section is completed._

| Section | Task(s) | Estimate | Work time | Effort vs. estimate | Token/tool usage (if observable) | Notes |
|---|---|---|---|---|---|---|
| 0. Start | 0.1-0.3 | 0.25 day | 0.2 h | Under | Not observable | Worktree `wt-plan-board-fulfillment`, branch `copilot/add-planned-board-fulfillment`, draft PR #37. Locked backend/frontend dependencies installed. Baseline transcript in `tmp/completed-boards-convo-issue.md` uses broad search/Project status and incorrectly denies Print associations; direct current semantic-query evidence reports the HDRY Project has 66 boards and 0 incomplete. The regression will be committed only in passing form. |
| 1. Finalize contract | 1.1-1.4 | 0.5 day | 0.2 h | Under | Not observable | Added typed fulfillment states, derived-rule contract, complete result shape, and evidence-envelope compatibility. |
| 2. Extend ontology | 2.1-2.4 | 0.5-0.75 day | 0.2 h | Under | Not observable | Ontology `0.4.0`, attempt semantics, mappings/ledger, derived-rule validation, and 53 focused ontology/contract tests passed. |
| 3. Unify queries | 3.1-3.5 | 0.75-1 day | 0.3 h | Under | Not observable | Shared evaluator, enriched project/board results, scoped batch lookup, spool evidence, consumer parity, and edge-case tests. Combined foundation suite: 168 passed. |
| 4. Correct agent routing | 4.1-4.5 | 0.5-0.75 day | 0.2 h | Under | Not observable | Added project filters, batch board tool, explicit routing/follow-up rules, and deterministic tool-trace tests. Agent/query focused suite: 57 passed. |
| 5. Documentation and UAT | 5.1-5.5 | 0.75-1 day | 0.6 h | Under | Not observable | Expanded fixture, deterministic/API/tool coverage, live-smoke assertions, use cases, and sequence docs. Docker UAT: 12 passed. Final live four-turn stack conversation: all HTTP 200 with 12 scoped sources and 33 evidence facts per reply; JSON saved under primary `tmp/`. |
| 6. Validate and deliver | 6.1-6.4 | 0.5 day | 0.3 h | Under | Not observable | Ruff and strict OpenSpec/Turtle checks pass; backend 364 passed, 1 configured live-test skip, 95.14% coverage; frontend lint/type/build and 179 tests pass. Implementation and tracking commits pushed; PR #37 targets `dev` and is ready for review. |
| **Total actual** | | **3-5 days** | **2.0 h** | **Under** | **Not observable** | |

**Variance vs. estimate:** About 90-95% under the 3-5 day estimate.
**Root cause (if variance > ~25%):** The existing semantic-contract, evidence,
query, Docker-UAT, and frontend chat-history patterns supported focused
extensions rather than new infrastructure. Independent ontology, query, agent,
and UAT work also proceeded in parallel before final integration and live
provider hardening.
