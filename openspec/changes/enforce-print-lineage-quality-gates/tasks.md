---
status: proposed
change-id: enforce-print-lineage-quality-gates
---

# Tasks: Enforce Print-Lineage Quality Gates

## 0. Start

- [ ] 0.1 Check out change and mark as in progress
- [ ] 0.2 Confirm `add-print-lineage-quality-gates` is merged and archived
- [ ] 0.3 Refresh the quality baseline against current `dev`

## 1. Phase 1 — Soft documentation signal

- [ ] 1.1 Add or improve backend docstrings until Interrogate reaches 70%
- [ ] 1.2 Raise `[tool.interrogate] fail-under` from 0 to 70
- [ ] 1.3 Keep the Interrogate workflow step report-only
- [ ] 1.4 Verify `ci.yml` remains the only blocking Ruff/pytest/coverage gate

## 2. Phase 2 — Hard documentation and complexity gates

- [ ] 2.1 Add or improve backend docstrings until Interrogate reaches 80%
- [ ] 2.2 Add Xenon to locked development dependencies
- [ ] 2.3 Remediate complexity until Xenon B/A/A thresholds pass
- [ ] 2.4 Raise Interrogate to 80 and remove its `continue-on-error`
- [ ] 2.5 Enable the Xenon B/A/A workflow step without `continue-on-error`
- [ ] 2.6 Keep Pydocstyle report-only

## 3. Verification and repository configuration

- [ ] 3.1 Run Ruff lint/format and the full pytest coverage gate
- [ ] 3.2 Run Interrogate at 80% and Xenon B/A/A locally
- [ ] 3.3 Validate this change with `--strict --no-interactive`
- [ ] 3.4 Verify the hard-gate workflow on a representative pull request
- [ ] 3.5 Configure `Print-Lineage Quality` as a required status check
- [ ] 3.6 Document the final baseline and rollback procedure
