# Tasks: update-print-log-ux

## 0. Start

- [x] 0.1 Check out change and mark as in progress

## 1. Backend — planned time field

- [x] 1.1 Add `planned_time_s: int | None = None` to `PrintMeta` in
      `tools/print-lineage/src/lineage/models.py`
- [x] 1.2 Verify existing Print nodes are unaffected (null default, no
      migration needed) — confirm with a quick `GET /nodes?type=Print` check

## 2. Frontend — time inputs

- [x] 2.1 Replace the `actual_time_s` seconds input in the create form with
      two adjacent inputs: `actual_h` (hours) and `actual_m` (minutes),
      both optional integers. On submit, compute
      `actual_time_s = (actual_h * 3600) + (actual_m * 60)` and omit the
      field entirely if both are blank.
- [x] 2.2 Add paired `planned_h` + `planned_m` inputs for planned time
      (optional). On submit, compute `planned_time_s` the same way.
- [x] 2.3 Update the print list display to render times as "Xh Ym":
      - Helper: `function formatTime(s: number): string` — returns e.g.
        "2h 15m", "45m", "1h" (omits zero parts)
      - Show actual time if present
      - Show planned time alongside if present: "1h 20m / est. 1h 30m"

## 3. Frontend — GCode file picker

- [x] 3.1 Add a hidden `<input type="file" accept=".gcode,.3mf">` and a
      visible "Browse…" button next to the GCode file `<select>` in the
      create form
- [x] 3.2 On file selection, extract `file.name` and search the loaded
      `gcodes` list for a case-insensitive label match
- [x] 3.3 If matched: set `form.gcodeId` to the matched node's id and show
      a "✓ <filename> matched" inline confirmation beneath the field
- [x] 3.4 If not matched: show an inline prompt "Register '<filename>' as a
      new GCodeFile?" with Confirm / Skip buttons. On confirm, call
      `createNode({ type: 'GCodeFile', label: filename, meta: {} })`, reload
      the gcodes list, and auto-select the new node.
- [x] 3.5 Clear the match/prompt state when the dropdown selection is
      changed manually

## 4. Tests

- [x] 4.1 Add backend test: `POST /nodes` with `type=Print` and
      `meta.planned_time_s=3600` persists and round-trips correctly
- [x] 4.2 Add backend test: existing Print node without `planned_time_s`
      returns `null` for that field (no migration error)

## 5. Smoke test

- [x] 5.1 Open UI → Print Log → Log Print form shows "Actual time" as h + m
      inputs and a new "Planned time" h + m pair
- [x] 5.2 Log a print with actual 1h 20m and planned 1h 30m — list shows
      "1h 20m / est. 1h 30m"
- [x] 5.3 Click Browse, pick a .gcode file whose label IS already in the graph
      — confirm auto-select and "✓ matched" message
- [x] 5.4 Click Browse, pick a file NOT in the graph — confirm register prompt
      appears; confirm → new node created and auto-selected in dropdown
