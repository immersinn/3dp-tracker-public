## MODIFIED Requirements

### Requirement: FilamentSpool Node and Spool Tracking
The system SHALL support a `FilamentSpool` node type for tracking physical
filament spools. A FilamentSpool node SHALL carry: brand, material (PLA/PETG/
ASA/TPU/etc.), color, color_hex (optional), diameter_mm, kg_total, kg_remaining,
purchase_date, notes, and `spool_index` (int, optional). When a new
FilamentSpool node is created via `POST /nodes`, the system SHALL automatically
assign `spool_index` by counting existing FilamentSpool nodes with the same
`(brand, material, color)` triple and setting `spool_index = max_existing + 1`
(1-based; defaults to 1 when no indexed spool with that triple exists). The
index is scoped per `(brand, material, color)` triple so users can distinguish
physical copies of the same filament ("Bambu PLA White #1" vs "#2"). A
`GCodeFile` node SHALL carry a `filament_spec` field (intended material + color,
parseable from gcode filename conventions). A Print SHALL link to one or more
actual spools via `USED_SPOOL` edges; each `USED_SPOOL` edge SHOULD carry a
`sequence` integer prop (1-based) recording the order in which spools were loaded
during the print run, enabling spool-swap tracking when a spool runs out
mid-print. The system SHALL provide a `lineage backfill-spool-index` CLI
subcommand that groups existing unindexed FilamentSpool nodes by triple, shows
a dry-run table of proposed assignments sorted by `created_at`, and applies them
with `--yes` (idempotent: already-indexed nodes are skipped).

#### Scenario: Spool auto-index on creation
- **WHEN** two FilamentSpool nodes with brand="Bambu", material="PLA",
  color="White" are created in sequence
- **THEN** the first node has `meta.spool_index=1` and the second has
  `meta.spool_index=2`

#### Scenario: Index resets per triple
- **WHEN** a FilamentSpool with color="Gray" is created after two "White" spools
- **THEN** the "Gray" spool receives `meta.spool_index=1`

#### Scenario: Multi-spool print with sequence
- **WHEN** a Print node is linked to two FilamentSpool nodes via USED_SPOOL
  edges with `props.sequence=1` and `props.sequence=2`
- **THEN** querying the Print's USED_SPOOL edges returns both spools with their
  respective sequence values

#### Scenario: Backwards-compatible edge without sequence
- **WHEN** a USED_SPOOL edge is created without a `sequence` prop
- **THEN** the edge is persisted and retrievable; absence of `sequence` is not
  an error

#### Scenario: Spool consumption tracking
- **WHEN** a Print node has USED_SPOOL edges to one or more FilamentSpool nodes
- **THEN** querying a FilamentSpool's incoming USED_SPOOL edges returns all
  prints that consumed that spool

#### Scenario: GCodeFile carries intended filament spec
- **WHEN** a GCodeFile is created with filament_material="PETG" and
  filament_color="gray"
- **THEN** the node's meta fields reflect the intended filament spec,
  distinct from the actual spool(s) used at print time

#### Scenario: Backfill dry-run
- **WHEN** `lineage backfill-spool-index` is run without `--yes` on a DB
  containing unindexed FilamentSpool nodes
- **THEN** a table of proposed assignments is printed and no node meta is
  modified

#### Scenario: Backfill apply and idempotency
- **WHEN** `lineage backfill-spool-index --yes` is run
- **THEN** unindexed spools receive indices sorted by `created_at` within each
  triple; running the command a second time makes no changes

## ADDED Requirements

### Requirement: Print Log Multi-Spool Selection
The Print Log UI SHALL allow a user to associate zero, one, or multiple
FilamentSpool nodes with a single print entry. The form SHALL render a dynamic
list of spool-selector rows; each row has a dropdown bound to an existing spool
and a remove button. An "+ Add spool" button appends a new empty slot. On
submit, one `USED_SPOOL` edge SHALL be created per selected spool, with
`props.sequence` set to the 1-based position of that spool in the list.

#### Scenario: Add two spools to a print
- **WHEN** a user adds two spool rows in the Print Log form, selects a different
  spool in each row, and submits
- **THEN** the created Print node has two USED_SPOOL edges with sequence=1 and
  sequence=2 respectively

#### Scenario: Remove a spool row before submit
- **WHEN** a user adds two spool rows and clicks "×" on the first row
- **THEN** only the remaining spool row is submitted, creating one USED_SPOOL
  edge with sequence=1

#### Scenario: Zero spools is valid
- **WHEN** a user logs a print without adding any spool rows
- **THEN** the Print node is created with no USED_SPOOL edges (no error)
