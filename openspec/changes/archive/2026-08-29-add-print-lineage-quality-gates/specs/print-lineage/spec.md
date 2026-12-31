## ADDED Requirements

### Requirement: Backend Quality CI Workflow

The repository SHALL provide
`.github/workflows/print-lineage-quality.yml` for pull requests to `dev` that
modify `tools/print-lineage/**`, the quality workflow, or shared Python setup
configuration. The workflow SHALL also support manual dispatch.

The workflow SHALL run Ruff lint and format checks, Radon cyclomatic complexity
and maintainability reports, Interrogate docstring coverage, Pydocstyle, and
pytest with coverage against the print-lineage backend.

In Phase 0, quality-result commands SHALL use `continue-on-error: true` so
quality findings remain non-blocking. Checkout, environment setup, dependency
installation, missing expected report files, and artifact publication SHALL
remain blocking failures.

#### Scenario: Backend pull request produces quality reports
- **WHEN** a pull request to `dev` modifies `tools/print-lineage/**`
- **THEN** all five quality jobs run and expose their results

#### Scenario: Quality finding is report-only
- **WHEN** a quality-result command exits non-zero because it found a Phase 0
  quality issue
- **THEN** the result remains visible without failing the workflow

#### Scenario: Workflow infrastructure failure remains visible
- **WHEN** setup, dependency installation, or expected artifact publication
  fails
- **THEN** the affected job fails rather than reporting a successful baseline

#### Scenario: Complexity artifact is uploaded
- **WHEN** the complexity job completes its Radon scan
- **THEN** a `complexity-reports` artifact containing Radon CC JSON is
  available

#### Scenario: Coverage artifact is uploaded
- **WHEN** the test job completes its coverage scan
- **THEN** a `quality-coverage` artifact containing `coverage.xml` is available

### Requirement: Quality Tooling Development Dependencies

`tools/print-lineage/pyproject.toml` SHALL include versioned `radon`,
`interrogate`, and `pydocstyle` development dependencies. It SHALL retain the
existing Ruff, pytest, and coverage configuration and SHALL provide
`[tool.interrogate]` and `[tool.radon]` sections with Phase 0 report-only
defaults.

#### Scenario: Locked development install includes quality tools
- **WHEN** `uv sync --group dev --locked` runs in `tools/print-lineage/`
- **THEN** Radon, Interrogate, and Pydocstyle are available through `uv run`

#### Scenario: Existing coverage gate is preserved
- **WHEN** the quality tooling configuration is added
- **THEN** the existing 95% branch-coverage gate remains unchanged

#### Scenario: Interrogate Phase 0 threshold is non-blocking
- **WHEN** `uv run interrogate src/lineage/` runs with `fail-under = 0`
- **THEN** missing docstrings are reported without failing the command

### Requirement: Remediation Index Artifact

The change SHALL include
`artifacts/print-lineage-remediation.json` as a JSON object with `meta` and
`issues` members. `meta` SHALL identify the generation date, scanned source,
synchronized source revision, tools, totals, and category/priority counts.
`issues` SHALL be a flat array sorted by priority from high to low.

Every issue SHALL include `id`, `category`, `priority`, `file`, `line_start`,
`line_end`, `symbol`, `rule`, `message`, and `remediation_hint`. IDs SHALL be
unique, metadata totals SHALL match the array, and recorded paths and symbol
locations SHALL correspond to the synchronized source revision.

#### Scenario: Baseline provenance is inspectable
- **WHEN** an engineer reads the remediation index metadata
- **THEN** the exact `dev` source revision used for the scan is present

#### Scenario: Sub-agent filters a category
- **WHEN** a sub-agent filters `issues` by `category`
- **THEN** every result contains enough file, location, rule, and remediation
  information to investigate the issue

#### Scenario: Priority ordering is deterministic
- **WHEN** the remediation index is loaded
- **THEN** high-priority issues precede medium-priority issues, which precede
  low-priority issues
