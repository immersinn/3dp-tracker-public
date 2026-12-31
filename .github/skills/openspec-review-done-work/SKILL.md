---
name: openspec-review-done-work
description: Verify implementation completeness against an OpenSpec change by running checks (preferably in Docker), mapping evidence to tasks, and reporting pass/fail gaps.
argument-hint: "change-id and optional mode: docker-first|local-only|review-only"
---

# OpenSpec Review Done Work

Use this skill when implementation appears complete and you want an objective
"is this done?" review against the OpenSpec checklist.

## Goal

Produce a spec-aligned completion report with:
- test/lint/format evidence,
- task-by-task completion status,
- remaining gaps and exact next actions.

## Inputs

- `change-id` (required)
- `mode` (optional):
  - `docker-first` (default)
  - `local-only`
  - `review-only` (no command execution)

## Workflow

### 1. Load the spec baseline

1. Read in order:
   - `openspec/changes/<change-id>/proposal.md`
   - `openspec/changes/<change-id>/design.md` (if present)
   - `openspec/changes/<change-id>/tasks.md`
   - all delta specs under `openspec/changes/<change-id>/specs/`
   - `openspec/changes/<change-id>/effort.md` (if present)
2. Build a checklist map from each task item and a requirement/scenario map
   from each delta spec.

### 2. Collect implementation evidence

1. Inspect changed files and relevant modules.
2. Map code/tests/docs to each checklist item.
3. Map every requirement and scenario to specific test evidence. Flag
   requirements that are untested or only indirectly covered.
4. If `effort.md` exists, verify its Actual table has:
   - one row per top-level `tasks.md` section,
   - proposal-time **Estimate** plus completed **Work time**, **Effort vs.
     estimate**, **Token/tool usage (if observable)**, and **Notes** columns
     for every completed section,
   - a finalized **Total actual** row and dedicated **Variance vs. estimate** /
     **Root cause** fields below the table at closeout.
   Treat missing or placeholder Actual evidence as a completion gap. Do not
   invent usage data; `Not observable` is valid.

### 3. Validate execution evidence

#### Docker-first mode (preferred)

Run containerized checks when available:

```bash
# repo root
docker compose build
docker compose up -d
docker compose ps
```

Then run project validations in containers (or via compose services), such as:
- API health and endpoint checks
- frontend smoke/UAT checks
- unit tests and lint checks tied to touched areas

If containerized test commands are not defined yet, record this as a process
 gap and run best-effort host checks.

#### Local-only mode

Run local lint/test/format checks for touched components and record exact
commands and outcomes.

#### Review-only mode

Do not run commands; evaluate only code+task alignment and mark all runtime
checks as "not executed".

### 4. Task disposition rules

For each task line in `tasks.md`, set one status:
- `DONE` when evidence + validation exists,
- `PARTIAL` when implementation exists but validation is missing,
- `NOT DONE` when missing,
- `N/A` only with explicit reason.

Do not mark `[x]` in `tasks.md` unless status is `DONE`.

### 5. Optional second-pass review

When requested, run a second-pass code/spec audit with another agent/model and
compare findings with the primary review. Keep primary output authoritative and
list deltas from second-pass separately.

### 6. Closeout handoff

- If all tasks are DONE: recommend `openspec-cleanup`.
- If any task is PARTIAL/NOT DONE: provide exact remediation commands.

## Output format

```markdown
## OpenSpec Done-Work Review: <change-id>
- Mode: docker-first | local-only | review-only
- Overall: PASS | PARTIAL | FAIL

### Validation Evidence
- Commands run: ...
- Key results: ...
- Not run (and why): ...

### Task Mapping
| Task | Status | Evidence | Gap/Next action |
|---|---|---|---|
| 1.1 ... | DONE/PARTIAL/NOT DONE/N/A | file/test/command | exact fix |

### Requirement-to-Test Evidence
| Requirement/scenario | Test evidence | Status/gap |
|---|---|---|
| ... | test file/case/command | covered/missing |

### Effort Evidence
- Actual rows: complete/incomplete/not present
- Total and variance: finalized/incomplete/not applicable

### Recommendation
- Next skill: openspec-cleanup | openspec-work
- Immediate command: ...
```

## Guardrails

- Prefer Docker for reproducibility; do not fake execution evidence.
- Do not mark tasks complete without evidence.
- Keep review scoped to the requested `change-id`.
- Surface environment/tooling gaps explicitly (e.g., missing pnpm).
- Do not report PASS with missing requirement-to-test evidence or incomplete
  Actual rows when `effort.md` exists.

## Related Skills

- `openspec-work` — implement remaining checklist gaps
- `openspec-cleanup` — archive once all tasks are fully complete and merged
- `local-docker-compose` — compose lifecycle and diagnostics during review
- `refresh-dev-compose-uat` — refresh stack and run UAT smoke in one flow
- `workflow-info` — broader process orchestration
