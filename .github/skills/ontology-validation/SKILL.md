---
name: ontology-validation
description: Validate repository Turtle ontology documents with the isolated RDFLib environment.
argument-hint: "one or more .ttl paths"
---

# Ontology Validation

Use this skill to parse Turtle documents in this repository. It also checks
that terms from the document's namespace referenced by structural axioms are
declared as ontology classes or properties. It does not run OWL reasoning or
SHACL checks.

## Validate documents

From the repository root, run:

```bash
uv run python scripts/validate_turtle.py \
  tools/print-lineage/src/lineage/ontology/printing-process.ttl
```

Pass every relevant Turtle path in one command:

```bash
uv run python scripts/validate_turtle.py docs/first.ttl docs/second.ttl
```

The command prints `VALID <path>` for each successful document. It prints a
parser error as `INVALID <path>` and exits nonzero if any path is invalid.

After parsing, it checks terms referenced by `rdfs:subClassOf`, `rdfs:domain`,
`rdfs:range`, `rdfs:subPropertyOf`, and `owl:inverseOf`, including members of
an `owl:unionOf` expression. For an undeclared local term, it prints
`UNDECLARED <term> referenced by <axiom> on <subject>`, followed by
`INVALID <path>: structural reference validation failed`, and exits nonzero.

## Validate the packaged container resource

The application image installs the `lineage` package rather than serving the
source tree directly. Build it and parse the installed package resource:

```bash
cd tools
docker compose build api
docker run --rm tools-api python -c "\
from lineage.ontology_resources import load_ontology; \
load_ontology(); \
print('VALID packaged lineage ontology')"
```

This command validates the same canonical resource as the standalone validator
without relying on the development source bind mount.

## Create or recreate the environment

Install `uv` if it is unavailable:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Open a new shell so `uv` is on `PATH`, then create the Python 3.13
environment and install the pinned validation dependency:

```bash
uv sync --python 3.13
```

To recreate it after removing `.venv`, run the same `uv sync --python 3.13`
command. The root `pyproject.toml` and `uv.lock` define the isolated
validation environment. The application independently pins RDFLib because it
loads and validates the canonical packaged ontology at runtime.
