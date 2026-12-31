# Design: Add Print-Lineage Backend Quality Gates

## Context

The `print-lineage` FastAPI backend lives in `tools/print-lineage/` and uses
`uv` for dependency management with `pyproject.toml` as the single config file.
Existing quality tooling: Ruff (lint/format), Bandit (security), pytest + cov.
The existing `ci.yml` already runs lint, security, and test jobs on PRs to
`dev`.

This change adds a **separate, parallel quality workflow** rather than
extending `ci.yml`, for two reasons:

1. **Isolation**: quality gate strictness evolves independently of the ship
   gate. We can tighten `print-lineage-quality.yml` without touching the
   critical lint/test gating path.
2. **Path-scoping**: quality checks only need to run when the Python backend
   or its config changes — not on frontend-only PRs.

## Goals / Non-Goals

**Goals**
- Produce CI-generated complexity, MI, and docstring coverage reports as PR
  artifacts.
- Establish a clear upgrade path from report-only → soft gate → hard gate via
  code comments and `pyproject.toml` thresholds.
- Produce a machine-readable remediation index for sub-agent automation.

**Non-Goals**
- Blocking PRs in Phase 0.
- Enforcing gates on the existing `ci.yml` jobs.
- Covering the frontend (`tools/print-lineage-ui/`).

## Decisions

### Decision: Separate workflow file
**What**: `.github/workflows/print-lineage-quality.yml` (new) rather than
extending `.github/workflows/ci.yml` (existing).  
**Why**: Avoids coupling quality-gate iteration to the critical ship gate.
Separate file makes phase progression diffs clean and reviewable.

### Decision: `continue-on-error: true` as Phase 0 mechanism
**What**: Quality-result steps carry `continue-on-error: true`. Checkout,
environment setup, dependency installation, and artifact publication remain
blocking, and expected report files are required before publication.
**Why**: Findings remain visible without blocking delivery, while broken
tooling cannot produce a success-shaped baseline.

### Decision: `interrogate fail-under = 0` in pyproject.toml
**What**: The threshold lives in `pyproject.toml` (not the workflow YAML) so
it can be raised without touching CI files.  
**Why**: Config-in-one-place principle; also makes threshold changes visible
in code review diffs.

### Decision: Xenon as a commented stub
**What**: The Xenon gate is present in `print-lineage-quality.yml` as a
commented-out step with `uv run xenon` (no `uv pip install`).  
**Why**: Documents the Phase 2 intent while keeping the tool out of dev
dependencies until it is actually needed, avoiding version drift.  
**Alternative rejected**: Adding `xenon` to dev deps now — premature; adds
install overhead for a tool not yet in use.

### Decision: Remediation JSON in `openspec/changes/.../artifacts/`
**What**: The 134-issue remediation scan result lives alongside this change's
documentation rather than in a top-level `openspec/` file.  
**Why**: Keeps the root `openspec/` directory clean; co-locates the artifact
with its context (plan, usage guide, spec delta). Its metadata records the
`dev` source revision used to generate the baseline.

### Decision: Existing CI remains the ship gate
**What**: `.github/workflows/ci.yml` remains the single source of truth for
blocking Ruff, pytest, and coverage checks. The quality workflow duplicates
those commands only to provide a self-contained report view.
**Why**: Phase 0 must not weaken current enforcement or create a second,
divergent ship gate. Future Interrogate and Xenon enforcement is proposed in
`enforce-print-lineage-quality-gates`.

## Tool Selection

| Tool | Role | Phase |
|---|---|---|
| `ruff` | Lint + format | 0 (already in CI) |
| `radon cc` | Cyclomatic complexity report | 0 |
| `radon mi` | Maintainability index report | 0 |
| `radon raw` | LOC / raw metrics | 0 |
| `interrogate` | Docstring coverage report + gate | 0 report / 1–2 gate |
| `pydocstyle` | Docstring style report | 0 |
| `xenon` | Complexity hard gate | 2 (stub only now) |

## Baseline Scan Results (2026-08-29)

Highest-priority issues identified:

| File | Symbol | Metric | Value |
|---|---|---|---|
| `api.py` | `_project_build_plan` | CC | 27 (rank D) |
| `api.py` | `_validate_planning_edge` | CC | 25 (rank D) |
| `api.py` | `agent_chat` | CC | 18 (rank C) |
| `api.py` | (module) | MI | 8.3 |
| `scanner.py` | (module) | MI | 49.2 |
| all modules | (docstrings) | coverage | 19.9% overall |

Full index: `artifacts/print-lineage-remediation.json`.

## Risks / Trade-offs

- **Risk**: Report-only phase provides no enforcement — hotspots may grow.  
  **Mitigation**: The remediation index provides a concrete backlog, and the
  enforcement progression is tracked by
  `enforce-print-lineage-quality-gates`.

- **Risk**: `pydocstyle` has overlapping rules with `ruff D`-series.  
  **Mitigation**: Acceptable redundancy in Phase 0 (both report-only); revisit
  when enabling enforcement to pick one.

## Follow-up

Phase 1/2 decisions and implementation tasks live in the separate,
proposal-only `enforce-print-lineage-quality-gates` change. They are not part
of this Phase 0 implementation.
