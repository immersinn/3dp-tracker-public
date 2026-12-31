---
name: ontology-agent-uat
description: Run isolated deterministic and explicitly credential-gated live UAT for the ontology-grounded agent.
argument-hint: "deterministic|live|all|--cleanup"
---

# Ontology Agent UAT

Run the helper from anywhere inside the intended Git worktree:

```bash
.github/skills/ontology-agent-uat/run-ontology-agent-uat.sh deterministic
```

The helper resolves that invoking worktree with Git, confirms that
`tools/print-lineage/Dockerfile` has a named `uat` build target, and builds
only `tools/print-lineage` as the Docker build context. It tags the resulting
image with the current branch and full commit, so images from other worktrees
are not selected or removed.

## Deterministic UAT

```bash
.github/skills/ontology-agent-uat/run-ontology-agent-uat.sh deterministic
```

This builds the `uat` target and runs its default deterministic test command:

```text
pytest tests/test_ontology_agent_uat.py --no-cov -v
```

It rejects `--env-file` and never supplies one to Docker. The disposable test
container is run with `docker run --rm`; the uniquely tagged image remains for
repeat runs.

## Live provider smoke test

Live UAT may contact OpenAI or Anthropic and can incur provider cost. It is
never included in the deterministic command. Use a local, untracked env file:

```bash
.github/skills/ontology-agent-uat/run-ontology-agent-uat.sh live \
  --env-file /secure/path/ontology-agent.env \
  --acknowledge-live-provider
```

Before starting Docker, the helper reads the file without sourcing it or
printing secret values. It requires:

- `AGENT_PROVIDER=openai` with nonempty `OPENAI_API_KEY`, or
  `AGENT_PROVIDER=anthropic` with nonempty `ANTHROPIC_API_KEY`;
- a nonempty `AGENT_MODEL`.

Only after that preflight does Docker receive the file, solely through
`docker run --env-file`. The live container additionally receives
`RUN_LIVE_AGENT_TESTS=1` and runs:

```text
pytest tests/live/test_ontology_agent_live.py --no-cov -v
```

Do not place provider credentials in Dockerfiles, build arguments, image
environment declarations, tracked files, or command-line arguments.

## Both suites

```bash
.github/skills/ontology-agent-uat/run-ontology-agent-uat.sh all \
  --env-file /secure/path/ontology-agent.env \
  --acknowledge-live-provider
```

`all` preflights the live file before Docker starts, builds once, runs the
deterministic container with no env file, then runs the live container with
the env file and `RUN_LIVE_AGENT_TESTS=1`.

## Cleanup

```bash
.github/skills/ontology-agent-uat/run-ontology-agent-uat.sh --cleanup
```

This removes only the image whose branch-and-commit tag belongs to the
invoking worktree. It does not prune Docker globally and does not affect
containers or images produced by other branches or worktrees.
