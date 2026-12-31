# Change: Print Log Editing and Validation

## Why

Print logs are write-once today — the UI exposes only a create form and a
read-only list. Users who enter incorrect metadata (wrong print time, wrong
result) have no recourse. Additionally, the create form allows submitting with
zero print time (the value is silently dropped) and with no project, gcode
file, or spool associated (no warning is shown).

## What Changes

- **Edit mode in Print Log form** — each print card gets an Edit button that
  re-opens the existing form pre-filled with the card's current values. On
  submit the form calls `PATCH /nodes/{id}` (already exists; no backend changes
  needed), then refreshes the print list. The PATCH payload merges edited
  fields into the print's existing `meta` (rather than replacing it) so that
  fields not shown in the form (e.g. `photo_paths`) are preserved — the
  backend replaces `meta` wholesale on update, it does not merge.
- **Association editing in edit mode** — editing a print also allows
  changing its linked Project, GCode file, and Filament spool(s). On save,
  the form diffs the selected associations against the print's existing
  edges: it deletes edges that are no longer selected (`DELETE /edges/{id}`)
  and creates edges for new selections (`POST /edges`), both of which already
  exist as API endpoints — no backend changes needed.
- **Print time validation** — on create and edit, at least one of `actual_time_s`
  or `planned_time_s` must be non-zero. An inline error "Print time is required"
  blocks submission if both are empty or zero.
- **Missing-association confirmation** — on create and edit, if the user has
  not set a project, a gcode file, and at least one spool, a confirmation
  dialog lists which are absent ("This print has no project / gcode file /
  filament spool — save anyway?"). The user can confirm to proceed or cancel.
  This is a soft gate, not a hard block.

## Impact

- Affected specs: `print-lineage`
- Affected code:
  - `tools/print-lineage-ui/src/pages/PrintLog.tsx` (primary)
  - `tools/print-lineage-ui/src/api/client.ts` (verify `updateNode`,
    `createEdge`, `deleteEdge` exist — they already do)
- No backend changes required — `PATCH /nodes/{id}` with `PrintMeta` Pydantic
  validation already handles updates correctly, and `POST /edges` /
  `DELETE /edges/{id}` already support the association-diffing needed for
  edit mode.

## Non-Goals

- Deleting individual print log records (separate concern).
- Backend validation for missing associations (frontend-only warning).
