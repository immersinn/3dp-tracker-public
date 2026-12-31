## ADDED Requirements

### Requirement: Ontology-Agent Branch-Built UAT Skill

The repository SHALL provide an ontology-agent UAT skill with an executable
helper that builds a dedicated test image from the invoking worktree and runs
the approved deterministic ontology-agent UAT suite without source bind
mounts. The skill SHALL link the canonical UAT contract, deterministic suite,
live smoke source, and repository UAT guide.

The helper SHALL require an explicit live acknowledgement and explicit
environment-file path before it runs a real-provider smoke test. It SHALL
validate only the presence of the configured provider, model, and matching
credential; it SHALL pass the environment file only to the disposable
container at runtime and SHALL NOT print, source, commit, or bake credential
values into an image.

#### Scenario: Deterministic branch UAT runs without credentials

- **WHEN** a contributor invokes the skill helper in deterministic mode from a
  supported worktree
- **THEN** it builds the dedicated UAT image from that worktree revision
- **AND** it runs the approved deterministic ontology-agent UAT suite without
  loading an environment file or invoking a provider

#### Scenario: Live UAT requires explicit guarded configuration

- **WHEN** a contributor invokes the live UAT command
- **THEN** the helper refuses to start a container unless it receives explicit
  acknowledgement, an explicit environment-file path, a supported provider, a
  model, and the provider's matching credential
- **AND** it supplies the environment file only through Docker runtime
  configuration for the disposable live-test container

#### Scenario: Required live result is reported separately

- **WHEN** the branch-built UAT stage is reported for delivery
- **THEN** the deterministic suite result and required live-provider smoke
  result are recorded separately
- **AND** a deterministic pass does not conceal a missing, skipped, or failed
  live result
