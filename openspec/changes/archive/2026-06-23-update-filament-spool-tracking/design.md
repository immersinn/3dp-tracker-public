## Context

FilamentSpool nodes are created ad hoc via the Print Log form. Users accumulate
multiple spools of the same brand/material/color with no way to tell them apart.
Mid-print spool swaps are common (spool runs out) but unrecordable in the current
single-spool form.

## Goals / Non-Goals

- Goals:
  - Auto-assign a per-triple index to every new spool so identical-looking spools
    are distinguishable at a glance
  - Allow a print record to reference an ordered list of spools (one per swap)
  - Provide a safe, opt-in backfill path for existing nodes
- Non-Goals:
  - A dedicated spool management page (create/edit/delete outside Print Log)
  - Tracking grams consumed per spool within a single print
  - Reordering spools after the print is logged

## Decisions

**Index scope: per `(brand, material, color)` triple, not global**
- Rationale: "White PLA #2" tells the user which of their white PLA spools; a
  global counter ("Spool #47") is opaque.
- Alternative: global auto-increment — rejected because it provides no semantic
  context and breaks down when spools are deleted.

**Index stored in `spool_index` meta field, NOT embedded in `label`**
- Rationale: `label` is user-editable and could diverge; `spool_index` is
  assigned once by the system and never changed. The UI renders the index
  alongside the label in dropdown options (`{label} #{spool_index}`), but the
  canonical index lives in meta.
- Label generation at create time: `POST /nodes` constructs the label from
  `[brand, material, color].filter(Boolean).join(' ')` (current behavior), then
  sets meta `spool_index`; the label itself does NOT include the number (keeps
  labels stable if index logic changes).

**Backfill is opt-in via CLI, not automatic**
- Rationale: silently assigning indices to existing nodes could confuse users
  who already have label-based naming conventions. Dry-run first; user confirms.
- Ordering within a backfill group: sorted by `created_at` ascending so the
  oldest spool gets index 1.

**`sequence` prop on USED_SPOOL edge, not a separate node**
- Rationale: spool swap order is metadata on the relationship, not a first-class
  entity. Storing it in `props` keeps the model flat and avoids a new node type.
- Backwards compatibility: edges created before this change have no `sequence`;
  code reading edges must handle `props.get('sequence')` being absent.

## Risks / Trade-offs

- Index once assigned is never re-assigned. If a user deletes spool #1, spool #2
  retains its index — there is no gap-filling. This is acceptable (like apartment
  numbers) but may surprise users.
- Backfill ordering by `created_at` is deterministic but arbitrary; user may
  disagree with the assignment. They can re-run with `--yes` after manually
  editing meta if needed (future concern).

## Open Questions

None — all design decisions resolved above.
