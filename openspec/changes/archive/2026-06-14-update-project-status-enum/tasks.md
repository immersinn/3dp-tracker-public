# Tasks: update-project-status-enum

## 0. Start

- [x] 0.1 Check out change and mark as in progress

## 1. Backend — model

- [x] 1.1 Add `ProjectStatus` enum to `tools/print-lineage/src/lineage/models.py`:
      values `planned`, `in_progress`, `blocked`, `paused`, `complete`
- [x] 1.2 Update `ProjectMeta.status` type from `str` to `ProjectStatus`,
      default to `ProjectStatus.planned`

## 2. Backend — API endpoint

- [x] 2.1 Add `GET /meta/project-statuses` to `api.py` returning an ordered
      list of `{"value": str, "label": str}` — label is the human-readable
      form (e.g. `"in_progress"` → `"In Progress"`)

## 3. Backend — migration

- [x] 3.1 Create `tools/print-lineage/scripts/migrate_project_status.py`:
      load all Project nodes from `LINEAGE_DB`, for each node whose `meta.status`
      is not a valid `ProjectStatus` value, update it to `in_progress` and
      write back to DB
- [x] 3.2 Add `migrate-status` target to `tools/print-lineage/Makefile` that
      runs the script via `uv run`
- [x] 3.3 Run the migration against `data/lineage.db` and confirm both existing
      projects are now `in_progress`

## 4. Backend — tests

- [x] 4.1 Add test to `tests/test_api.py`: `POST /nodes` with an invalid status
      value returns 422
- [x] 4.2 Add test: `GET /meta/project-statuses` returns all 5 statuses in order
- [x] 4.3 Add test: `POST /nodes` with valid `ProjectStatus` value round-trips
      correctly

## 5. Frontend — API client

- [x] 5.1 Add `ProjectStatus` type and `getProjectStatuses()` fetch helper to
      `tools/print-lineage-ui/src/api/client.ts`

## 6. Frontend — MetaForm

- [x] 6.1 Update `MetaForm.tsx` to accept an optional `statusOptions` prop
      (`{value: string, label: string}[]`)
- [x] 6.2 When `nodeType === "Project"` and `statusOptions` is provided, render
      `status` as a `<select>` instead of a free-text `<input>`

## 7. Frontend — Projects page

- [x] 7.1 In `Projects.tsx`, fetch statuses on mount via `getProjectStatuses()`
      and pass to `MetaForm` as `statusOptions`

## 8. Frontend — ProjectDetail page

- [x] 8.1 In `ProjectDetail.tsx`, fetch statuses on mount and pass to `MetaForm`
      on the edit form

## 9. Smoke test

- [x] 9.1 Open UI at `http://localhost:5173/projects` — create form shows Status
      as a dropdown with 5 options
- [x] 9.2 Create a new project with status `blocked` — verify it persists and
      displays correctly on the detail page
- [x] 9.3 Confirm the two existing projects show `in_progress` after migration
