# Phase 6: Quality Review and Release Gate

## Purpose

This phase records the completion review for the build-planning slice. It
supplements, but does not replace, the implementation checklist in
[`tasks.md`](tasks.md). A checked task records that implementation work was
attempted; this review records whether it has sufficient executable evidence
to release or archive the change.

The required feature behavior remains defined by:

- [`proposal.md`](proposal.md) for scope and the implementation gate
- [`design.md`](design.md) for the corrected `GCodeFile` board model and the
  deferred browser E2E workflow
- [`specs/make-project-lifecycle/spec.md`](specs/make-project-lifecycle/spec.md)
  for build-part, board, and burndown requirements
- [`specs/print-lineage/spec.md`](specs/print-lineage/spec.md) for standard
  `Print` integration and non-lineage planning links

## Review Outcome

**Status: PASS — quality gate satisfied.**

The implementation meets the quality gate established for this review:
**at least 95% lifecycle coverage with passing UI/browser test evidence**.

## Evidence Collected

| Area | Result | Evidence |
|---|---|---|
| OpenSpec structure | Pass | `openspec validate add-make-project-lifecycle --strict --no-interactive` succeeds. |
| Backend behavior | Pass | `uv run pytest -q --cov-report=xml` passes 183 tests, including atomic endpoint and planning-integrity regressions. |
| Backend coverage | Pass | The canonical full suite reaches 97.20% branch-aware coverage and enforces the 95% backend threshold. |
| Backend checks | Pass | `uv run ruff format --check .`, `uv run ruff check .`, and `uv run bandit -q -r src/lineage/ -c pyproject.toml` pass. |
| UI test harness | Pass | Default Vitest execution uses jsdom and setup cleanup; 186 browser-unit tests pass. |
| UI coverage | Pass | Lifecycle-scoped V8 coverage reaches 99.28% statements/lines, 95.69% branches, and 100% functions; it enforces 95% for all four metrics. |
| UI checks | Pass | `corepack pnpm run type-check`, `corepack pnpm run lint`, and `corepack pnpm run build` pass. |
| Diff hygiene | Pass | `git diff --check` is clean for the lifecycle change. |

## Findings

### Browser and UI coverage blocker

The test files named by task 5.7 provide executable jsdom browser-unit evidence:

- `tools/print-lineage-ui/src/components/FileBrowseField.test.tsx`
- `tools/print-lineage-ui/src/pages/ProjectDetail.test.tsx`
- `tools/print-lineage-ui/src/pages/PrintLog.test.tsx`

The configured runner already uses jsdom, imports
`@testing-library/jest-dom/vitest`, and performs cleanup between tests. The
lifecycle-scoped 95% coverage gate passes; the browser-unit harness is
reproducible in local and CI environments.

The full rendered-browser E2E workflow remains explicitly deferred in
[`design.md`](design.md#integration-e2e-missing-) and
[`sample-project-test.md`](sample-project-test.md); it is not an exit
criterion for this remediation.

### Planning integrity remediation

The PR feedback remediation adds the following protections:

- planning edges now validate node types, cardinality, duplicate references,
  and positive integer board sequences at the API boundary;
- a `Print` linked to a planned board cannot use a different `GCodeFile`;
- board reordering uses one transactional backend operation rather than
  independent create/delete edge requests; and
- deleting a Project with a build plan requires a second UI confirmation and
  an explicit API cascade override before its owned parts and boards are
  deleted atomically.

### Corrected model test gap

Task 5.3 requires all planned-board target fixtures to use `GCodeFile`.
`tools/print-lineage/tests/test_graph.py:test_planning_edges_excluded_from_lineage`
now creates `PlannedBoard --TARGETS--> GCodeFile`, preserving the
lineage-exclusion assertion under the corrected model.

## Exit Criteria

Before this change can move to OpenSpec cleanup:

1. Maintain a minimum of **95% for frontend lines, functions, branches, and
   statements**, and **95% for backend lines, branches, and statements**, for
   their explicit lifecycle scopes.
2. Re-run `git diff --check` with the canonical coverage commands.
3. Re-run strict OpenSpec validation and a done-work review; only then update
   any task disposition or proceed to `openspec-cleanup`.

## Follow-Up Ownership

The remediation is implementation work, not an archival action. Use
`openspec-work` on this change or create an approved follow-up change if the
coverage/tooling work must be isolated from the current PR.
