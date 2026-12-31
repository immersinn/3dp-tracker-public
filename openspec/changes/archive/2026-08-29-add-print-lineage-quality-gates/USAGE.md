# Using the Print-Lineage Remediation Index

## Overview

`artifacts/print-lineage-remediation.json` is a point-in-time Phase 0 baseline
for the synchronized print-lineage backend. Read `meta.source_revision` before
using line locations so work is anchored to the source that was scanned.

Baseline summary:

| Category | Count | Priority |
|---|---:|---|
| Complexity | 25 | medium/high |
| Maintainability index | 7 | medium/high |
| Docstrings | 102 | low |
| **Total** | **134** | 9 high / 23 medium / 102 low |

Ruff reported no violations. Interrogate measured 19.9% docstring coverage.

## JSON shape

```json
{
  "meta": {
    "generated_at": "2026-08-29",
    "source": "tools/print-lineage/src/lineage",
    "source_revision": "<git-commit>",
    "docstring_coverage_percent": 19.9,
    "ruff_violations": 0,
    "total_issues": 134,
    "by_category": {},
    "by_priority": {}
  },
  "issues": [
    {
      "id": "complexity:src/lineage/api.py:_project_build_plan",
      "category": "complexity",
      "priority": "high",
      "file": "src/lineage/api.py",
      "line_start": 489,
      "line_end": 624,
      "symbol": "_project_build_plan",
      "rule": "radon-cc",
      "message": "Cyclomatic complexity 27 (rank D) — consider decomposing",
      "remediation_hint": "Break into smaller focused functions/methods..."
    }
  ]
}
```

## Filtering examples

```python
import json
from pathlib import Path

path = Path(
    "openspec/changes/add-print-lineage-quality-gates/"
    "artifacts/print-lineage-remediation.json"
)
data = json.loads(path.read_text())

high_priority = [
    issue for issue in data["issues"] if issue["priority"] == "high"
]
api_issues = [
    issue
    for issue in data["issues"]
    if issue["file"] == "src/lineage/api.py"
]
```

Before dispatching remediation work, compare the current source revision with
`meta.source_revision`. If they differ, use symbols rather than trusting stored
line numbers, or regenerate the baseline.

## Sub-agent task input

Provide one issue plus repository context:

```json
{
  "task": "fix-quality-issue",
  "backend_root": "tools/print-lineage",
  "source_revision": "<meta.source_revision>",
  "issue": {
    "id": "complexity:src/lineage/api.py:_project_build_plan",
    "file": "src/lineage/api.py",
    "symbol": "_project_build_plan",
    "rule": "radon-cc",
    "remediation_hint": "Break into smaller focused functions/methods."
  },
  "constraints": [
    "Do not change public API contracts",
    "Preserve the existing coverage gate",
    "Run the relevant metric, Ruff, and pytest after changes"
  ]
}
```

The agent should verify the source revision, read surrounding code, add or
preserve tests, apply a focused change, and rerun both the targeted metric and
the repository quality gates.

## Regenerating raw scan inputs

From `tools/print-lineage/`:

```bash
uv sync --group dev --locked
uv run radon cc src/lineage/ -a -s -j > /tmp/radon-cc.json
uv run radon mi src/lineage/ -s -j > /tmp/radon-mi.json
uv run radon raw src/lineage/ -s -j > /tmp/radon-raw.json
uv run ruff check src/lineage/ --output-format json > /tmp/ruff.json
uv run interrogate src/lineage/ -vv
uv run pydocstyle src/lineage/
```

The checked-in index is the Phase 0 snapshot, not a continuously generated
artifact. Generator automation and quality enforcement belong to follow-up
work, not PR #16.
