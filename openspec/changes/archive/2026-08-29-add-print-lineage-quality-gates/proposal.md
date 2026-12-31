---
status: active
change-id: add-print-lineage-quality-gates
---

# Change: Add Print-Lineage Backend Quality Gates

## Why

The `print-lineage` Python backend has no automated complexity or documentation
quality checks beyond linting and tests. Without measurable baselines, code
health degrades silently: cyclomatic complexity creeps up, maintainability
index falls, and docstring coverage stays low — making the codebase harder to
onboard engineers to, riskier to change, and more expensive to refactor.

A refreshed scan against synchronized `dev` source (2026-08-29) identified 134
issues across 7 modules, including two rank-D functions
(`_project_build_plan`, `_validate_planning_edge`) and a module-wide
Maintainability Index of 8.3 in `api.py`. The remediation data is captured in
`artifacts/print-lineage-remediation.json` and can feed a fleet of sub-agents
to drive targeted fixes.

## What Changes

- **New CI workflow** `.github/workflows/print-lineage-quality.yml` runs on
  PRs touching `tools/print-lineage/**` (and related config/workflow files).
- **Phase 0 (this change):** quality-result steps are report-only
  (`continue-on-error: true`). Quality findings do not block a PR, while
  checkout, setup, dependency, and artifact failures remain visible failures.
  - Ruff lint + format check
  - Radon cyclomatic complexity, maintainability index, and raw metrics reports
  - Interrogate docstring-coverage report
  - Pydocstyle docstring-style report
  - Pytest with coverage artifact upload
- **Phase 1 / Phase 2:** a concise progression stub remains in workflow
  comments; enforcement is tracked separately by
  `enforce-print-lineage-quality-gates`.
- **`pyproject.toml` additions** (dev dependencies + tool config sections for
  `radon`, `interrogate`).
- **Remediation index** `artifacts/print-lineage-remediation.json` — 134
  structured issues with file + line locations and remediation hints, ready for
  sub-agent consumption.

## Out of Scope (this change)

- Phase 1/2 enforcement (raising thresholds, removing `continue-on-error`)
- Actual code remediation of hotspots
- Cognitive complexity tooling (Lizard)
- Branch-protection required-status-check configuration

## Impact

- Affected specs: `print-lineage`
- Affected code: `tools/print-lineage/pyproject.toml`,
  `.github/workflows/print-lineage-quality.yml`
- No breaking changes — purely additive CI + config
