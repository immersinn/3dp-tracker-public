---
status: active
change-id: add-print-lineage-quality-gates
---

# Tasks: Add Print-Lineage Backend Quality Gates

## 0. Start

- [x] 0.1 Check out change and mark as in progress

## 1. Phase 0 — Baseline CI (report-only)

- [x] 1.1 Add `radon`, `interrogate`, `pydocstyle` to `[dependency-groups] dev`
        in `tools/print-lineage/pyproject.toml`
- [x] 1.2 Add `[tool.interrogate]` config section (`fail-under = 0`)
- [x] 1.3 Add `[tool.radon]` config section
- [x] 1.4 Create `.github/workflows/print-lineage-quality.yml` with path-scoped
        PR trigger and five report-only jobs (lint, complexity, docstring-coverage,
        docstring-style, test)
- [x] 1.5 Run all tools locally and generate `artifacts/print-lineage-remediation.json`
- [x] 1.6 Synchronize with current `dev`, preserve the existing 95% branch
        coverage gate, and regenerate `uv.lock`

## 2. Documentation artifacts

- [x] 2.1 Capture remediation index as `artifacts/print-lineage-remediation.json`
- [x] 2.2 Write `USAGE.md` — sub-agent consumption guide for the remediation JSON
- [x] 2.3 Migrate `openspec/print-lineage-quality-plan.md` into this change dir
        as `quality-plan.md`
- [x] 2.4 Refresh proposal, design, spec, plan, and usage guidance for the
        synchronized baseline
- [x] 2.5 Create the proposal-only `enforce-print-lineage-quality-gates`
        follow-up change for Phase 1/2

## 3. Verification

- [x] 3.1 Validate the remediation index schema, counts, ordering, IDs, paths,
        and symbol locations
- [x] 3.2 Run Ruff lint/format and the full pytest coverage gate
- [x] 3.3 Run all Phase 0 quality commands locally
- [x] 3.4 Validate both OpenSpec changes with `--strict --no-interactive`

## 4. Pull request handoff

- [x] 4.1 Push the synchronized branch and verify fresh CI and quality artifacts
- [x] 4.2 Update PR #16 for Phase 0 scope and mark it ready for review
