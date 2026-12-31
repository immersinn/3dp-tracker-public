## Context

The Phase 0 workflow reports Ruff, Radon, Interrogate, Pydocstyle, and pytest
results. Existing CI already hard-enforces Ruff, tests, and 95% branch coverage.
The initial documentation and complexity baselines are below the intended hard
thresholds, so enforcement must follow remediation rather than immediately
blocking all backend changes.

## Goals / Non-Goals

**Goals**
- Introduce a visible 70% documentation soft threshold.
- Reach and enforce 80% global Interrogate coverage.
- Reach and enforce Xenon B/A/A complexity thresholds.
- Keep one source of truth for existing ship gates.

**Non-Goals**
- Pydocstyle enforcement
- Diff-only ratchets
- Cognitive complexity tooling
- Frontend checks

## Decisions

### Decision: Existing CI owns Ruff and pytest enforcement

`.github/workflows/ci.yml` remains the only blocking Ruff, pytest, and coverage
gate. The quality workflow may continue to show those results, but Phase 1/2
does not create duplicate enforcement.

### Decision: Global Interrogate thresholds

Phase 1 sets `[tool.interrogate] fail-under = 70` while the workflow step
retains `continue-on-error: true`. Phase 2 raises the threshold to 80 and
removes `continue-on-error`.

Global thresholds are intentionally preferred over changed-file ratchets to
keep configuration local and behavior easy to reproduce.

### Decision: Xenon enters at Phase 2

Phase 2 adds Xenon as a locked development dependency and enables:

```text
--max-absolute B --max-modules A --max-average A
```

Complexity remediation must make that command pass before it becomes a required
status.

### Decision: Pydocstyle remains report-only

Pydocstyle findings are useful for remediation but overlap with possible Ruff
docstring rules. Enforcement requires a separate decision and is not part of
this change.

### Decision: Branch protection is activated last

Required-status configuration is an out-of-band repository administration
task. It occurs only after the Phase 2 workflow passes on the synchronized
branch and a representative pull request.

## Risks / Trade-offs

- Global thresholds require up-front remediation.
  - Mitigation: keep 70% report-only and add tests before refactoring hotspots.
- Separate quality and ship workflows duplicate report execution.
  - Mitigation: only `ci.yml` owns existing Ruff/pytest enforcement.
- Enabling branch protection too early could block delivery.
  - Mitigation: activate the required status only after hard gates are green.

## Migration Plan

1. Refresh the Phase 0 baseline.
2. Add documentation until the 70% soft threshold is met.
3. Raise Interrogate to 70 while retaining report-only behavior.
4. Remediate documentation and complexity until 80% and Xenon B/A/A pass.
5. Enable both hard gates.
6. Require the successful quality status in branch protection.

Rollback consists of removing the new required status and restoring the last
passing thresholds; existing `ci.yml` ship gates remain unchanged.
