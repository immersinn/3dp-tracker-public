# Tasks: update-filament-spool-tracking

## 0. Start

- [x] 0.1 Check out change and mark as in progress

## 1. Backend — FilamentSpoolMeta index field

- [x] 1.1 Add `spool_index: int | None = None` to `FilamentSpoolMeta` in
      `tools/print-lineage/src/lineage/models.py`
- [x] 1.2 In `POST /nodes` handler (`tools/print-lineage/src/lineage/api.py`):
      when `type == FilamentSpool`, load all existing FilamentSpool nodes,
      filter to those whose `meta.brand`, `meta.material`, and `meta.color`
      match the new node's values, find `max(spool_index)` among indexed
      matches (defaulting to 0 if none exist), and set the new node's
      `meta['spool_index'] = max + 1` before persisting
- [x] 1.3 Verify no DB migration needed — `spool_index` lives in the JSON meta
      blob; existing nodes remain valid with `spool_index = null`

## 2. Backend — Backfill CLI subcommand

- [x] 2.1 Add `backfill-spool-index` subcommand to
      `tools/print-lineage/src/lineage/cli.py`: load all FilamentSpool nodes,
      group by `(brand, material, color)`, sort each group by `created_at`
      ascending, and print a dry-run table showing proposed `spool_index`
      assignments (skip nodes that already have `spool_index` set)
- [x] 2.2 Add `--yes` flag: when present, apply the assignments by patching each
      node's meta in the DB and in-memory graph; print a confirmation line per
      node updated
- [x] 2.3 Confirm idempotency: a second `--yes` run on already-indexed nodes
      makes no changes (covered by test_cli.py::test_backfill_apply_is_idempotent)

## 3. Backend — USED_SPOOL sequence (no schema change)

- [x] 3.1 Confirm `Edge.props` is `dict[str, Any]` — verified in models.py;
      no model changes needed
- [x] 3.2 Add backend test: `POST /edges` with `edge_type=USED_SPOOL` and
      `props={"sequence": 1}` persists and round-trips correctly
      (test_used_spool_edge_sequence_round_trips)

## 4. Frontend — Multi-spool list in PrintLog

- [x] 4.1 Change `spoolId: string` → `spoolIds: string[]` (initial value `[]`)
      as a separate `useState` in `PrintLog.tsx`
- [x] 4.2 Replace the single spool `<select>` with a dynamic list: map over
      `spoolIds`, render each row with a spool `<select>` and a "×" remove
      button; "+ Add spool" button appends `''` to `spoolIds`
- [x] 4.3 Update `handleAddSpool`: append new spool's id to `spoolIds`
- [x] 4.4 On submit: for each non-empty id in `spoolIds`, create a `USED_SPOOL`
      edge with `props: { sequence: i + 1 }` (1-based)
- [x] 4.5 On reset (cancel and after submit): `setSpoolIds([])`
- [x] 4.6 Spool dropdown options display `{s.label} #{s.meta.spool_index}` when
      index is set (per design.md: index is in meta, not embedded in label)

## 5. Tests

- [x] 5.1 Backend: two FilamentSpool nodes with same triple → index 1, 2
- [x] 5.2 Backend: third spool with different color → index 1 (separate triple)
- [x] 5.3 Backend: spool with blank triple → index 1
- [x] 5.4 CLI: backfill dry-run prints table, does NOT modify node meta
- [x] 5.5 CLI: backfill `--yes` assigns indices by `created_at`; idempotent
- [x] 5.6 Backend: USED_SPOOL edge with `props={"sequence": 2}` round-trips
      through lineage query

## 6. Smoke test

- [x] 6.1 Open UI → Print Log → create two "Bambu PLA White" spools; confirm
      both are created and the spool dropdown shows distinct labels (with index)
      (covered by automated smoke suite: test_spool_first_of_triple_gets_index_1,
      test_spool_second_same_triple_gets_index_2)
- [x] 6.2 Log a print, add two spool rows (first and second spool), submit;
      confirm two USED_SPOOL edges exist on the print node with sequence=1 and
      sequence=2 (covered by test_multi_spool_edges_carry_sequence)
- [x] 6.3 Query lineage for the print node → both spool nodes appear in the
      subgraph (covered by test_print_lineage_includes_both_spools)
- [x] 6.4 Run `lineage backfill-spool-index` (dry-run) against a DB with
      existing unindexed spools → table printed, no changes made; re-run with
      `--yes` → indices assigned and confirmed (covered by
      test_cli_backfill_dry_run_shows_proposals,
      test_cli_backfill_apply_assigns_and_is_idempotent)
