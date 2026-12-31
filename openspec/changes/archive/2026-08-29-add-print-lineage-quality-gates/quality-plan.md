# Print-Lineage Backend Quality Rollout

## Current state

Phase 0 is implemented by this change. It adds a path-scoped, report-only
quality workflow and a point-in-time remediation index generated from the
synchronized backend source.

The existing `.github/workflows/ci.yml` remains the ship gate for Ruff, pytest,
and 95% branch coverage. Phase 0 does not weaken or replace those checks.

## Phase 0 behavior

- Ruff lint and format results are repeated in the quality view but remain
  governed by the blocking CI workflow.
- Radon reports cyclomatic complexity, maintainability index, and raw metrics.
- Interrogate reports docstring coverage with `fail-under = 0`.
- Pydocstyle reports docstring presence and style findings.
- Pytest produces the quality coverage artifact; blocking test and coverage
  enforcement remains in `ci.yml`.
- Quality-result steps are non-blocking.
- Setup, dependency, missing-report, and artifact publication failures remain
  blocking so a broken scan cannot look successful.

## Synchronized baseline

The refreshed baseline is stored in
`artifacts/print-lineage-remediation.json`. Its metadata records the exact
`dev` source revision used for the scan.

Current summary:

| Category | Count |
|---|---:|
| Complexity | 25 |
| Maintainability index | 7 |
| Docstrings | 102 |
| **Total** | **134** |

The most severe hotspots are `_project_build_plan` (CC 27),
`_validate_planning_edge` (CC 25), and the `api.py` module (MI 8.3). This
change records those findings but does not remediate application code.

## Future enforcement

Phase 1/2 are intentionally outside this change. They are tracked by the
proposal-only `openspec/changes/enforce-print-lineage-quality-gates/` package.
That proposal owns Interrogate/Xenon enforcement decisions and repository
status-check configuration without duplicating the existing Ruff/pytest ship
gates.

## Non-goals

- Refactoring current hotspots
- Enforcing Pydocstyle
- Changed-file quality ratchets
- Cognitive complexity tooling
- Archiving this change before PR #16 merges
