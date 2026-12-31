# Change: Update Filament Spool Tracking

## Why

Two gaps in the current spool model create confusion during daily use:

1. **No disambiguation between identical spools** — multiple spools of the same
   brand/material/color produce duplicate labels (e.g. three "Bambu PLA White"
   nodes), making it impossible to tell which physical spool was used in a print.

2. **Only one spool per print** — the Print Log form allows selecting a single
   spool, but a spool can run out mid-print requiring a swap. There is no way to
   record that a print consumed two spools in sequence.

## What Changes

### Backend — FilamentSpool auto-index

- Modified: `FilamentSpoolMeta` — add `spool_index: int | None = None` field
- Modified: `POST /nodes` handler for `FilamentSpool` — on creation, query
  existing FilamentSpool nodes with the same `(brand, material, color)` triple
  and assign `spool_index = max_existing_index + 1` (1-based, defaulting to 1
  if no indexed spool with that triple exists); stored in the meta JSON blob
- Label convention: when `spool_index` is present the generated label includes
  it as a suffix, e.g. `"Bambu PLA White #2"`

### Backend — Backfill CLI command

- Added: `lineage backfill-spool-index` CLI subcommand — loads all existing
  FilamentSpool nodes, groups by `(brand, material, color)`, and prints a
  dry-run table of proposed index assignments; applies on `--yes`; idempotent
  (skips nodes that already have `spool_index` set)

### Backend — USED_SPOOL edge sequence prop

- Modified: `USED_SPOOL` edge convention — callers SHOULD include
  `sequence: int` (1-based) in `props` to indicate position in the spool run
  for a given print; absence is tolerated for backwards compatibility (no schema
  change required; `props` is already a free-form dict)

### Frontend — Multi-spool Print Log

- Modified: `PrintLog.tsx` — replace single `spoolId: string` form field with
  `spoolIds: string[]`; UI shows a list of spool-selector rows, each with a
  spool dropdown and "×" remove button; an "+ Add spool" button appends a new
  empty slot
- Modified: `PrintLog.tsx` — on submit, create one `USED_SPOOL` edge per
  selected spool, passing `props: { sequence: <1-based position> }`
- Modified: `PrintLog.tsx` — "New spool" inline creation appends the new spool
  to the `spoolIds` list rather than replacing a single value

## Impact

- Affected specs: `print-lineage` (MODIFIED: FilamentSpool Node and Spool
  Tracking)
- Affected code:
  - `tools/print-lineage/src/lineage/models.py` — `FilamentSpoolMeta`
  - `tools/print-lineage/src/lineage/main.py` — `POST /nodes` handler
  - `tools/print-lineage/src/lineage/cli.py` — new backfill subcommand
  - `tools/print-lineage-ui/src/pages/PrintLog.tsx` — multi-spool form
- No breaking changes: `spool_index` field is optional; existing USED_SPOOL
  edges without a `sequence` prop remain valid
- No database migration: all new fields live in existing JSON meta/props blobs
