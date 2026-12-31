# Change: Update Project Status to Validated Enum

## Why

Project `status` is currently a free-text string with a comment listing four
informal values (`designing/printing/complete/paused`). There is no validation,
no API contract for what values are valid, and the UI renders it as a plain text
input. Existing records in the DB already show drift (`"in progress"` with a
space, missing entirely). This change formalises the field as a server-defined
enum, exposes the valid values through the API, and updates the UI to a
dropdown — so the field is always in a known state.

## What Changes

### Backend (`tools/print-lineage/`)

- New: `ProjectStatus` enum in `models.py`:
  `planned | in_progress | blocked | paused | complete`
- Modified: `ProjectMeta.status` type changes from `str` to `ProjectStatus`,
  default becomes `ProjectStatus.planned`
- New endpoint: `GET /meta/project-statuses` — returns ordered list of
  `{value, label}` objects for UI consumption
- New script / one-off migration: update all existing Project nodes whose
  `meta.status` is not a valid `ProjectStatus` value to `in_progress`
  (covers: `null`, `""`, `"designing"`, `"printing"`, `"in progress"`, any
  other legacy string)

### Frontend (`tools/print-lineage-ui/`)

- Modified: `api/client.ts` — add `getProjectStatuses()` fetch helper
- Modified: `MetaForm.tsx` — when `nodeType === "Project"`, render `status`
  as a `<select>` populated from the API instead of a free-text `<input>`
- Modified: `Projects.tsx` — fetch statuses on mount, pass to MetaForm
- Modified: `ProjectDetail.tsx` — same; status dropdown on the edit form

## Migration

Two records exist in the live DB at `data/lineage.db`:
- One with no `status` field (empty meta) → set to `in_progress`
- One with `status = "in progress"` (space, not underscore) → set to `in_progress`

Migration is a small Python script (`tools/print-lineage/scripts/migrate_project_status.py`)
that can be run directly or via a Makefile target. It does not require a schema
change — only a JSON blob update on the affected rows.

## Impact

- Affected specs: `print-lineage` (modified)
- Affected code:
  - `tools/print-lineage/src/lineage/models.py`
  - `tools/print-lineage/src/lineage/api.py`
  - `tools/print-lineage-ui/src/api/client.ts`
  - `tools/print-lineage-ui/src/components/MetaForm.tsx`
  - `tools/print-lineage-ui/src/pages/Projects.tsx`
  - `tools/print-lineage-ui/src/pages/ProjectDetail.tsx`
- New files:
  - `tools/print-lineage/scripts/migrate_project_status.py`
- Breaking: `POST /nodes` and `PATCH /nodes/{id}` now reject unknown
  `status` values on Project nodes (Pydantic validation error → 422)

## Out of Scope

- Status fields on any node type other than Project
- Status-based filtering or search
- Status transition rules / workflow enforcement
