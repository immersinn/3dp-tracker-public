## ADDED Requirements

### Requirement: Backend Quality Gate Enforcement

After Phase 0 is merged, the repository SHALL progressively enforce
documentation and complexity metrics in the dedicated print-lineage quality
workflow. `.github/workflows/ci.yml` SHALL remain the sole blocking source for
Ruff, pytest, and code coverage.

Phase 1 SHALL set the global Interrogate threshold to 70% while retaining
report-only workflow behavior. Phase 2 SHALL enforce global Interrogate
coverage of at least 80% and Xenon thresholds of maximum absolute B, maximum
module A, and maximum average A.

Pydocstyle SHALL remain report-only. The quality workflow SHALL become a
required pull-request status only after its Phase 2 hard gates pass.

#### Scenario: Phase 1 exposes documentation debt without blocking
- **WHEN** global Interrogate coverage is below 70% during Phase 1
- **THEN** the quality workflow reports the failed threshold without blocking
  the pull request

#### Scenario: Existing ship gates retain ownership
- **WHEN** Ruff, pytest, or coverage enforcement changes
- **THEN** the blocking configuration remains in `ci.yml` rather than being
  duplicated in the quality workflow

#### Scenario: Phase 2 blocks insufficient documentation
- **WHEN** global Interrogate coverage is below 80% during Phase 2
- **THEN** the quality workflow fails

#### Scenario: Phase 2 blocks excessive complexity
- **WHEN** Xenon reports a function worse than B, a module worse than A, or an
  average worse than A
- **THEN** the quality workflow fails

#### Scenario: Pydocstyle remains informational
- **WHEN** Pydocstyle reports a finding
- **THEN** the finding remains visible without blocking the pull request

#### Scenario: Required status is activated safely
- **WHEN** Interrogate 80% and Xenon B/A/A pass on the Phase 2 implementation
- **THEN** repository branch protection requires the `Print-Lineage Quality`
  status for pull requests to `dev`
