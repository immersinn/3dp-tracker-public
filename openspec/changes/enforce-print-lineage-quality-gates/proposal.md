---
status: proposed
change-id: enforce-print-lineage-quality-gates
---

# Change: Enforce Print-Lineage Quality Gates

## Why

Phase 0 records complexity and documentation baselines without blocking
delivery. A separate approved change is required to improve those baselines and
progressively enforce the new metrics without duplicating the Ruff, pytest, and
coverage gates already owned by `.github/workflows/ci.yml`.

## What Changes

- Phase 1 raises the global Interrogate threshold to 70% while retaining
  report-only behavior as a soft signal.
- Phase 2 raises Interrogate to 80% and makes it blocking.
- Phase 2 adds Xenon and enforces maximum complexity grades B/A/A.
- Documentation and complexity remediation occur before each hard threshold is
  activated.
- The `Print-Lineage Quality` status becomes required only after its hard gates
  pass reliably.

## Out of Scope

- Duplicating blocking Ruff, pytest, or coverage checks from `ci.yml`
- Enforcing Pydocstyle
- Changed-file-only ratchets
- Cognitive complexity tools such as Lizard
- Frontend quality gates
- Implementing any enforcement in PR #16

## Impact

- Affected specs: `print-lineage`
- Affected code: `.github/workflows/print-lineage-quality.yml`,
  `tools/print-lineage/pyproject.toml`, backend documentation and remediation
- Repository administration: branch-protection required-status configuration
- Prerequisite: merged Phase 0 `add-print-lineage-quality-gates` change
