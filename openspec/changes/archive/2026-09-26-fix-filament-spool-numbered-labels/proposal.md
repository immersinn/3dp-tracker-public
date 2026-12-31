## Why

Identical physical spools remain ambiguous because the Print Log selector does
not display their assigned metadata index.

## Observed Behavior

The API assigns `meta.spool_index` to newly created FilamentSpool nodes and the
backfill assigns missing metadata indices. The Print Log dropdown renders only
`spool.label`, so same-label spools remain indistinguishable even though their
stable indices are present.

## Expected Behavior

Every Print Log spool dropdown option displays the user-editable stored label
followed by the assigned `meta.spool_index` as `#N` (for example,
`Bambu PLA White #2`). Stored labels remain unchanged; metadata is the
canonical index source.

## Reproduction

1. In Print Log, choose **+ New spool**, enter `Bambu`, `PLA`, and `White`,
   then add it twice.
2. Observe that API responses contain `meta.spool_index` values 1 and 2 but
   both selector options display only `Bambu PLA White`.

## Evidence

- `tools/print-lineage/src/lineage/api.py` assigns the next
  `spool_index` before persisting `POST /nodes`, but does not derive a label.
- `tools/print-lineage-ui/src/pages/PrintLog.tsx` derives an unnumbered inline
  label from brand/material/color and renders `spool.label` in each selector.
- Backend and CLI tests already verify assignment and idempotency of
  `meta.spool_index`; the missing regression is selector rendering.
- Archived `2026-06-23-update-filament-spool-tracking/design.md` explicitly
  chooses metadata as the canonical index and says the index is **not**
  embedded in `label`.
- The archive's completed task 4.6 requires dropdown options to display
  `{s.label} #{s.meta.spool_index}` when an index is set.

## What Changes

- Restore the archived `#N` selector display from existing metadata.
- Preserve stored labels, index allocation, and backfill behavior unchanged.

## Implementation

- Added `formatSpoolLabel` in `PrintLog.tsx`, which displays
  `{label} #{spool_index}` only when `meta.spool_index` is a positive integer.
- Applied the formatter to every Print Log spool selector option, including
  the existing reload path after inline spool creation.
- Added UI regression coverage for duplicate indexed labels across selector
  rows, a reloaded inline-created spool, plus legacy, zero, and negative index
  values without an invented suffix.
- No API, backend, SQLite schema, stored node label, metadata, or migration
  changes were required.

## Restoration Scope

- Format each Print Log dropdown option from `spool.label` plus
  `spool.meta.spool_index` when the index is a valid positive integer.
- Leave unindexed legacy spools readable by displaying their stored label
  without an invented suffix.
- Cover existing indexed, newly created indexed, and unindexed legacy selector
  options with focused frontend regression tests.

## Regression Acceptance

- Two same-label spools with `meta.spool_index` values 1 and 2 render as
  `Bambu PLA White #1` and `Bambu PLA White #2` in every Print Log spool row.
- A newly created inline spool is reloaded with its server-assigned index and
  immediately renders the numbered selector identity.
- An unindexed legacy spool renders its stored label without `#undefined`,
  `#null`, or another invented value.
- Stored node labels and metadata are not changed by selector rendering.

## Non-Goals

- Embedding `spool_index` in persisted labels or renaming existing nodes.
- Changing API index allocation, CLI backfill, index scope, or deletion
  behavior.
- Adding spool management and consumption features.
- Changing `USED_SPOOL` sequencing, Print associations, or unrelated labels.
- Renaming arbitrary user-custom labels that cannot safely be identified as
  labels requiring this convention.

## Spec Impact

None. This restores the archived, implemented UI contract that renders the
existing metadata index alongside the stored label; it does not change
persistence or capability semantics.

## Impact

- Affected code: `tools/print-lineage-ui/src/pages/PrintLog.tsx`.
- Affected tests:
  `tools/print-lineage-ui/src/pages/PrintLog.test.tsx`.
- No backend, API, persisted-label, metadata, database, or migration change.
- Planning validation: the experimental `bug-fix` schema has no spec deltas.
  `openspec validate <change> --strict` currently invokes legacy
  delta validation and its missing-delta warning is unavoidable. Validate the
  schema and change artifacts with schema-aware commands without fake deltas;
  archive with `--skip-specs` after implementation.
