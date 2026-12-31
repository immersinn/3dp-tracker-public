# Change: Update Print Log UX

## Why

Three usability gaps in the Print Log identified from daily use:

1. **Time entry is in raw seconds** — entering and reading `actual_time_s` as
   a plain integer forces mental conversion. A 2h 15m print should be entered
   and displayed as "2h 15m", not "8100".

2. **No planned time field** — there is no way to record how long a print was
   expected to take, making it impossible to compare estimate vs. actual or
   notice consistent over/under-estimates.

3. **GCode file selection is graph-only** — the current dropdown only lists
   GCodeFile nodes already registered in the graph. When logging a print from
   a file on disk, the user must first scan/add the node separately, then
   return to the Print Log. A file-picker shortcut closes this gap by letting
   the user browse to the file and auto-match or register the node inline.

## What Changes

### Backend

- Modified: `PrintMeta` in `models.py` — add `planned_time_s: int | None = None`
  (storage remains in seconds for all time fields; conversion is UI-only)

### Frontend — time inputs

- Modified: `PrintLog.tsx` create form — replace the single `actual_time_s`
  number input with paired `h` + `m` integer inputs; convert to seconds on
  submit. Label becomes "Actual time".
- Modified: `PrintLog.tsx` create form — add paired `h` + `m` inputs for
  "Planned time" (optional). Stored as `planned_time_s`.
- Modified: `PrintLog.tsx` print list display — render both times as "Xh Ym"
  (omit hours if zero, omit minutes if zero). Show planned alongside actual
  when both are present, e.g. "1h 20m / planned 1h 30m".

### Frontend — GCode file picker

- Modified: `PrintLog.tsx` GCode field — add a "Browse" button
  (`<input type="file" accept=".gcode,.3mf">`) next to the existing dropdown.
  When a file is selected:
  1. Extract the filename from the browser `File` object.
  2. Search existing GCodeFile nodes for a label match (case-insensitive,
     exact filename).
  3. If matched: auto-select that node in the dropdown and show a
     "✓ matched" confirmation.
  4. If not matched: show an inline "Register as new GCodeFile?" prompt;
     on confirmation, `POST /nodes` with `type=GCodeFile`, `label=<filename>`,
     `path=null` (user can fill path later via scan), then auto-select the
     new node.

## Constraints and Notes

**Browser file path restriction:** `<input type="file">` gives only the
filename, not the full host path. The `path` field on a GCodeFile node
registered via this flow will be `null` until a subsequent directory scan
matches it by filename. This is a known limitation; the alternative (a native
file-manager integration) is documented as out of scope in
`add-docker-compose-infra`.

**Storage is always seconds:** `actual_time_s` and `planned_time_s` remain
integer seconds in the DB and API. The h/m decomposition lives only in the UI.

## Impact

- Affected specs: `print-lineage` (modified)
- Affected code:
  - `tools/print-lineage/src/lineage/models.py` (PrintMeta)
  - `tools/print-lineage-ui/src/pages/PrintLog.tsx`
- No API endpoint changes (new field passes through existing generic meta path)
- No schema migration required (`planned_time_s` defaults to `null`, existing
  rows unaffected)

## Out of Scope

- Native OS file-manager integration (needs host-side helper; see
  `add-docker-compose-infra` proposal notes)
- Editing existing Print records (no edit form exists yet)
- Bulk time import from gcode header parsing (gcode parser already extracts
  `estimated_time_s` during scan; surfacing it in the form is a future task)
