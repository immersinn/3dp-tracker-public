# Phase 7: Successor-Agent Handoff

## Purpose

This document is the authoritative handoff for finishing PR
[#15](https://github.com/immersinn/3dp-tracker/pull/15) and archiving the
`add-make-project-lifecycle` OpenSpec change. It supplements:

- [`proposal.md`](proposal.md) for approved scope;
- [`design.md`](design.md) for the final `GCodeFile`-centered model;
- [`tasks.md`](tasks.md) for the implementation checklist;
- [`review.md`](review.md) for the release gate;
- [`specs/make-project-lifecycle/spec.md`](specs/make-project-lifecycle/spec.md)
  for lifecycle behavior; and
- [`specs/print-lineage/spec.md`](specs/print-lineage/spec.md) for lineage and
  standard `Print` integration.

This is a state-transfer document, not evidence that the current working tree
is merge-ready.

## Current State

| Item | State | Implication |
|---|---|---|
| Branch | `copilot/add-make-project-lifecycle` | Correct implementation branch. |
| Pushed commit | `b8d03b2` (`fix: enforce lifecycle coverage gate`) | Latest code visible on PR #15. |
| PR | Open, non-draft, targeting `dev`, mergeable/CLEAN at last check | Do not merge until the local remediation is committed, pushed, and revalidated by new checks. |
| Existing PR checks | Green for pushed commit `b8d03b2` | These checks do **not** cover the uncommitted remediation. |
| Local remediation | Present in tracked backend, frontend, test, and documentation files | Must be protected, completed, validated, committed, and pushed. |
| OpenSpec checklist | All tasks currently checked | This is stale as release evidence while the current local tree fails the coverage gate. |
| `review.md` | Says PASS using 155 backend and 180 frontend tests | Stale; replace only after the final local tree and pushed commit pass. |
| Live backend result | 163 tests pass, branch-aware coverage 94.89% | Hard failure against the enforced 95% gate. |
| Frontend result | Previously passed after the local UI changes | Re-run after all remaining edits; do not rely on an earlier run. |

## Release Blockers

| Blocker | Evidence | Required action |
|---|---|---|
| Missing API integration coverage | `tools/print-lineage/tests/test_api.py` has no local diff after a review agent accidentally reverted its uncommitted additions. The uncovered code is the generic `POST /edges` missing-source/missing-target guards and both new atomic creation endpoints. | Restore HTTP-level success and failure tests for `POST /projects/{id}/build-parts`, `POST /build-parts/{id}/planned-boards`, and generic edge 404 behavior. Assert both SQLite and in-memory graph state. |
| Backend coverage below threshold | Current full suite passes 163 tests but reports 94.89% branch-aware coverage. Missing paths are centered on `api.py` lines 726/728 and 763-833. | Add the missing API tests and rerun the canonical backend gate until it reaches at least 95%. |
| Release evidence is stale | `tasks.md` is complete and `review.md` says PASS using pre-remediation counts, while the live backend gate currently fails. | After all gates pass, update `review.md` with the final commands, counts, coverage, and fresh PR-check evidence. Keep task 6.3/release disposition honest until then. |
| Local work is not durable | Material fixes remain uncommitted, and one automated reviewer already destroyed uncommitted test work. | Before another automated review, persist `git diff` to durable session storage or create a scoped checkpoint commit. Never use destructive checkout/reset commands on this tree. |

## Documentation Comment Remediation

The current local tree addresses the material Copilot documentation findings:
the graph contract uses `SlicedFile --EXPORTED_TO--> GCodeFile` and allows
many print attempts per GCode file; the UI legend uses fuchsia/cyan for
`BuildPart`/`PlannedBoard`; planning creation and reorder docs describe the
atomic POST/PATCH transactions; planned-board GCode locking matches the UI;
the sample uses the repository `data/` location; and design coverage describes
the final GCode-target model.

## Local Change Inventory

The following lifecycle-related paths were modified locally at handoff time:

| Area | Paths | Purpose |
|---|---|---|
| Backend API/model/storage | `tools/print-lineage/src/lineage/api.py`, `db.py`, `models.py` | Atomic BuildPart/PlannedBoard creation, legacy `REFERENCES` compatibility, explicit missing-node edge errors, graph synchronization. |
| Backend tests | `tools/print-lineage/tests/test_db.py` | Transaction helper success/rollback tests. These do not replace missing HTTP integration tests. |
| Frontend API | `tools/print-lineage-ui/src/api/client.ts`, `lifecycle.ts`, `lifecycle.test.ts` | Client contracts for atomic planning operations. |
| Frontend pages/tests | `ProjectDetail.tsx`, `ProjectDetail.test.tsx`, `PrintLog.tsx`, `PrintLog.test.tsx` | Atomic endpoint wiring, planned-target lock, accessibility, regression tests. |
| Documentation | `docs/data-model.md`, `docs/workflows.md`, `tools/print-lineage/README.md` | Correct graph directions/cardinalities, workflow behavior, and node-color legend. |

Workspace hygiene:

- `tools/print-lineage-ui/coverage/` is generated output. Remove it before
  staging and consider ignoring it in a scoped follow-up.
- `openspec/TODO.md` is an unrelated, untracked inbox. Preserve it and do not
  include it in this PR.
- Use explicit path-based `git add`; never use `git add -A` in this working
  tree.

## PR Review Thread Matrix

GitHub showed 18 inline comments and only one thread marked resolved at the
time of review. Thread UI state is not proof of code status; use the
dispositions below and request a fresh review after pushing.

| # | Review concern | Path | Code disposition | Successor action |
|---|---|---|---|---|
| 1 | Missing project build-plan ID returned 500 | `api.py` | Fixed on pushed branch with explicit 404 | Retain regression test. |
| 2 | Missing planned-board context ID returned 500 | `api.py` | Fixed on pushed branch with explicit 404 | Retain regression test. |
| 3 | “First success” used editable `meta.date` | `api.py` | Fixed on pushed branch using `created_at` and ID tie-breaker | Retain deterministic-order test. |
| 4 | Board reorder buttons lacked accessible names | `ProjectDetail.tsx` | Fixed on pushed branch with button type and `aria-label` | Verify frontend accessibility test remains. |
| 5 | Removing `plannedBoardId` query left stale context | `PrintLog.tsx` | Fixed on pushed branch | Retain route-change test. |
| 6 | Planned-board effect omitted `editingId` dependency | `PrintLog.tsx` | Fixed on pushed branch | Retain race/dependency regression coverage. |
| 7 | Client-composed reorder could detach boards | `ProjectDetail.tsx`, backend | Fixed on pushed branch with transactional PATCH; workflow diagrams now match locally | Include the documentation update and retain the atomic reorder test. |
| 8 | Fresh planned print could select wrong GCode | `PrintLog.tsx`, `api.py` | Fixed on pushed branch for new prints; local remediation also locks plan-linked edits and documents that behavior | Include the documentation update and retain backend target validation. |
| 9 | BuildPart deletion orphaned PlannedBoards | `api.py` | Fixed on pushed branch with owned-board cascade | Retain cascade test. |
| 10 | Project deletion orphaned its plan | `api.py`, `ProjectDetail.tsx` | Fixed on pushed branch with explicit cascade override and second warning | Retain API/UI tests. |
| 11 | Untyped board sequence could crash summaries | `api.py` | Fixed on pushed branch with positive-integer validation | Retain bool/string/zero/negative tests. |
| 12 | Planning validation broke legacy `Project -> SourceLink` `REFERENCES` | `api.py` | Fixed locally by scoping new constraints to BuildPart sources | Add/restore API regression test, then push and re-review. |
| 13 | Part creation could leave an unowned BuildPart | `api.py`, `db.py`, `ProjectDetail.tsx` | Fixed locally with atomic endpoint and UI wiring | Restore endpoint tests covering success, errors, rollback, DB state, and graph state. |
| 14 | Board creation could leave a targetless/orphan board | `api.py`, `db.py`, `ProjectDetail.tsx` | Fixed locally with atomic endpoint and UI wiring | Restore endpoint tests covering success, duplicate sequence, invalid target, rollback, DB state, and graph state. |
| 15 | Data-model graph/table had wrong export direction and print cardinality | `docs/data-model.md` | Fixed locally: `SlicedFile -> GCodeFile`, `GCodeFile -> Print` one-to-many | Include in scoped commit. |
| 16 | README legend contradicted BuildPart/PlannedBoard colors | `tools/print-lineage/README.md` | Fixed locally to fuchsia/cyan | Include in scoped commit. |
| 17 | New part/board labels were not associated with controls | `ProjectDetail.tsx` | Fixed locally with `htmlFor`/`id` pairs | Retain accessibility assertions and include in scoped commit. |
| 18 | Workflow documented obsolete reorder algorithm | `docs/workflows.md` | Fixed locally: board creation is one atomic POST and reorder is one transactional PATCH in both prose and diagrams | Include in scoped commit. |

The latest review also repeated three suppressed concerns: edit-time planned
GCode safety, incorrect data-model cardinalities, and an unlabeled board Notes
field. They map to rows 8, 15, and 17.

## Required API Tests

Add HTTP-level cases to `tools/print-lineage/tests/test_api.py` for:

1. `POST /projects/{project_id}/build-parts`
   - success returns the part and `REALIZED_BY` edge;
   - missing project and wrong node type return 404;
   - invalid metadata returns 422;
   - the created node/edge exist in SQLite and the in-memory graph.
2. `POST /build-parts/{part_id}/planned-boards`
   - success returns the board, `REQUIRES_BOARD`, and `TARGETS`;
   - missing/wrong-type part returns 404;
   - missing/wrong-type GCode target returns 404/422 as implemented;
   - bool, zero, negative, and non-integer sequence values return 422;
   - duplicate sequence returns 409;
   - failure leaves no board or partial edges;
   - the created node/edges exist in SQLite and the in-memory graph.
3. Generic `POST /edges`
   - missing source returns 404;
   - missing target returns 404;
   - legacy `Project -> SourceLink` `REFERENCES` succeeds;
   - `BuildPart -> SlicedFile` duplicate/type constraints still apply.

`test_db.py` already exercises the transaction helpers directly. Do not
duplicate those unit tests; use the API tests to prove request validation,
error mapping, response shape, persistence, and graph synchronization.

## Implementation Risk Checks

The new database helpers commit node and edge rows atomically, then the API
mirrors them into the long-lived NetworkX graph. The successor must verify:

- a successful endpoint leaves SQLite and `_graph` with matching node/edge
  identities and attributes;
- a rejected request changes neither SQLite nor `_graph`;
- graph synchronization cannot fail after the database transaction without an
  explicit error/recovery path;
- `sqlite3.IntegrityError` maps to an intentional client error rather than a
  generic 500; and
- legacy non-BuildPart `REFERENCES` behavior remains compatible.

If graph-sync failure cannot be made safe with the current split write, use the
existing graph abstraction or reload the graph after a synchronization error;
do not report success while DB and in-memory state disagree.

## Successor Execution Order

1. **Protect current work**
   - inspect `git status` and `git diff`;
   - save a durable patch outside the repository working tree or make a scoped
     checkpoint commit before launching another review agent;
   - do not reset, checkout, or clean modified paths.
2. **Clean generated output**
   - remove only `tools/print-lineage-ui/coverage/`;
   - preserve `openspec/TODO.md`.
3. **Finish remediation**
   - restore the API tests listed above;
   - resolve any graph-sync risk exposed by the API tests.
4. **Run the canonical local gate**

   ```bash
   cd tools/print-lineage
   uv run ruff format --check .
   uv run ruff check .
   uv run bandit -r src/lineage/ -c pyproject.toml
   uv run pytest -q --cov-report=xml

   cd ../print-lineage-ui
   corepack pnpm test -- --coverage
   corepack pnpm run type-check
   corepack pnpm run lint
   corepack pnpm run build

   cd ../..
   openspec validate add-make-project-lifecycle --strict --no-interactive
   git diff --check
   ```

5. **Correct release evidence**
   - update [`review.md`](review.md) with the final test counts, coverage
     metrics, commands, and PASS/BLOCKED status;
   - update [`tasks.md`](tasks.md) only when its checked state matches the
     final evidence.
6. **Commit and push**
   - inspect `git diff --cached`;
   - stage only lifecycle remediation and this handoff;
   - commit with the required Copilot co-author trailer;
   - push `copilot/add-make-project-lifecycle`.
7. **Validate the pushed commit**
   - run `gh pr checks 15 --watch`;
   - request a fresh Copilot review;
   - remediate any new material findings and repeat the gate;
   - merge PR #15 into `dev` only when new checks and review are clear.
8. **Archive after merge**
   - fetch and fast-forward local `dev`;
   - run `openspec archive add-make-project-lifecycle --yes`;
   - run:

     ```bash
     openspec validate --changes --strict --no-interactive
     openspec validate --specs --strict --no-interactive
     ```

   - commit archive output on a new cleanup branch;
   - open a dedicated archive PR to `dev`, merge it when green, and delete the
     cleanup branch;
   - remove the implementation worktree and local/remote implementation branch
     only after verifying both PRs are merged and no uncommitted work remains.

## Definition of Done

The lifecycle change is across the line only when:

- missing API integration tests pass and backend coverage is at least 95%;
- frontend coverage remains at least 95% for statements, branches, functions,
  and lines;
- workflow documentation matches the atomic implementation and planned-target
  lock;
- `review.md` and `tasks.md` match current evidence;
- the scoped remediation commit is pushed and new PR checks pass;
- a fresh Copilot review has no unresolved material findings;
- PR #15 is merged to `dev`;
- the OpenSpec archive PR is validated and merged; and
- worktree and branch cleanup is complete.
