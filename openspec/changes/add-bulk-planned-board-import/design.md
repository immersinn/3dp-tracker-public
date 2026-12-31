## Context

The existing lifecycle surface in `ProjectDetail.tsx` creates a BuildPart and
then creates each PlannedBoard through a separate request. The current backend
already has transactional single-board creation: it validates a referenced
SlicedFile master, creates the board, writes `REQUIRES_BOARD` and `TARGETS`,
and reuses or creates `EXPORTED_TO`. The current scanner, however, walks
recursively and the generic `/scan` endpoint accepts any directory path.

The active `add-gcode-path-tracking` change also introduces scanner-facing UI
and browser path-registration behavior. This proposal therefore adds a
separate constrained bulk-import contract rather than changing the generic
scanner contract during an unresolved overlap.

## Goals

- Make a batch reviewable before any graph mutation.
- Keep one BuildPart and its referenced SlicedFile masters as the scope.
- Preserve canonical lineage and lifecycle invariants.
- Make duplicate handling deterministic by canonical exact path.
- Guarantee all-or-nothing commit and safe retries.
- Reject filesystem traversal and root escapes at the backend boundary.

## Non-Goals

- Recursive discovery or a general-purpose file-ingest framework.
- Automatic master inference from labels, directories, timestamps, or metadata.
- Changes to existing individual node/edge or planned-board endpoints.
- File movement, upload, deletion, or content hashing.
- A second print entity or any change to burndown semantics.

## Decisions

### Separate constrained bulk endpoints

Use dedicated lifecycle endpoints, for example:

- `POST /build-parts/{part_id}/planned-boards/bulk-import/preview`
- `POST /build-parts/{part_id}/planned-boards/bulk-import/commit`

The exact route names may follow repository conventions, but preview and commit
must remain distinct. Preview reads the allowlisted directory and returns a
stable ordered row set. Commit accepts the preview identity/fingerprint,
selected row edits, and an idempotency key. The generic `/scan` endpoint remains
compatible with its owning change unless a later approved change replaces it.

### Preview model and editable boundary

The preview request contains the server-visible `source_directory` and one
`default_sliced_file_id`. The response includes a `preview_id` or equivalent
fingerprint and rows ordered by canonical path. Each row contains a stable row
identity, canonical path, scanner-derived GCode metadata, default planned-board
label, default notes, default selected state (`true`), exact-path reuse status,
and the default producing master.

The commit request may edit only:

- `selected`;
- planned-board label;
- planned-board notes;
- producing `source_sliced_file_id`.

The path, row identity, discovery metadata, and target BuildPart are not
editable. The server rejects rows not present in the preview and rejects
duplicate or missing row identities. A row override must be a SlicedFile
referenced by the selected BuildPart. The default master is likewise validated
against that part.

### Canonical path and duplicate policy

The backend canonicalizes paths using the server's filesystem semantics,
resolves symlinks for containment checks, and compares the canonical result
exactly. Reuse is restricted to an existing `GCodeFile` with that exact
canonical path. A matching label at another canonical path creates or reuses a
different path-specific artifact; labels never select an existing GCodeFile.
Existing GCodeFile labels and metadata are not silently overwritten by an
import.

### Atomic commit and provenance

Under the existing graph mutation lock, commit revalidates the part, preview,
roots, rows, masters, current sequence maximum, and exact-path candidates.
Within one SQLite transaction it:

1. allocates or reuses each exact-path GCodeFile;
2. allocates each selected PlannedBoard;
3. appends `REQUIRES_BOARD` edges with positive unique sequences;
4. writes each `TARGETS` edge to the selected GCodeFile; and
5. reuses the same-source `SlicedFile --EXPORTED_TO--> GCodeFile` edge or
   creates it, while rejecting a different existing source.

Sequences are assigned to selected rows in preview order, beginning at the
BuildPart's current maximum plus one. Any error rolls back every node, edge,
and idempotency-record write. The in-memory graph is updated only after commit.
The operation must use the same canonical provenance rules as the existing
single-board creation path, not a parallel heuristic.

### Idempotency

The commit request carries a caller-generated idempotency key. A new
`bulk_planned_board_requests` SQLite table stores the unique key, target
BuildPart id, canonical request fingerprint, complete successful response JSON,
and created/updated timestamps. The record is written atomically with the graph
mutation.
A retry with the same key and identical fingerprint returns the stored result,
including stable created/reused identifiers and sequence assignments. The same
key with a different fingerprint returns a conflict and performs no writes.
Validation failures do not produce a partial result; whether failed attempts
are retained as audit records is an implementation detail, but they must not
make a later corrected request appear successfully committed under the old
result.

The table is added through the repository's existing SQLite migration path and
is durable across process restarts. A unique constraint on the idempotency key
serializes competing retries; the same key with a different BuildPart or
fingerprint is a conflict.

### Security and errors

Configured scan roots are an explicit backend allowlist, supplied through the
repository's configuration mechanism. The backend rejects an empty or
non-directory source, `..` traversal, absolute paths outside the allowlist,
symlink escapes, candidates outside the resolved root, and non-regular files.
The client cannot bypass these checks by changing preview JSON or commit rows.

Errors must be typed and actionable, with repository-appropriate HTTP status
codes. At minimum, distinguish invalid payload/root, forbidden
out-of-root/traversal, missing or wrong-type BuildPart/master, stale or
tampered preview, provenance/sequence conflict, idempotency-key conflict, and
unexpected transaction failure. Error responses must not look like a
successful partial import.

### Safer alternative considered

Changing the existing `/scan` endpoint to become non-recursive `.gcode`-only
would satisfy the narrow import but would silently break the generic scanner
and the Tools page proposed by `add-gcode-path-tracking`, which currently
expects recursive multi-type suggestions. A dedicated constrained mode and
bulk endpoints are safer: they preserve compatibility, make the security
boundary explicit, and leave reconciliation to the owning change before
implementation.

## UX Flow

1. From ProjectDetail, the user chooses **Import planned boards** for one
   BuildPart.
2. The user enters a server-visible directory and chooses the default
   producing SlicedFile master from that part's references.
3. Preview scans direct `.gcode` children only and displays all rows selected,
   sorted deterministically. Existing exact-path GCodeFiles are visibly marked
   for reuse.
4. The user may uncheck rows, edit board labels/notes, and choose a referenced
   master per row. There is no add-row action, and paths cannot be edited.
5. A confirmation step shows selected count, sequence range, and new/reused
   GCode counts. Confirm sends one commit request with a fresh idempotency key.
6. Success displays the stable result and reloads the build plan. Any error
   leaves the editor and its edits available for correction; preview itself
   never writes.

## Risks / Trade-offs

- **Filesystem changes between preview and commit** → re-scan/revalidate the
  snapshot and reject stale or changed rows instead of guessing.
- **A GCodeFile has conflicting provenance** → reject the whole batch, retain
  existing edges, and show the conflicting source.
- **Large directories** → non-recursive `.gcode` filtering bounds the discovery
  scope; implementation should still use the existing response-size limits.
- **Idempotency storage migration** → add and test the dedicated
  `bulk_planned_board_requests` table through the normal migration/backup path;
  do not hide it in an in-memory cache.
- **Overlap with active scanner UI work** → block implementation until
  `add-gcode-path-tracking` is delivered/reconciled and keep this proposal's
  dedicated boundary.

## Migration / Rollback Plan

During implementation, add `bulk_planned_board_requests` through the
repository's normal migration/backup process, deploy the backend contract
before enabling the UI, and gate the UI until both preview and commit endpoints
are available. A rollback disables the bulk-import entry point and endpoints;
the idempotency table may remain inert so prior successful response records are
not lost. Existing nodes, edges, individual board creation, and print history
remain untouched. A failed batch transaction leaves no imported graph or
successful idempotency records.

## Open Questions

None. The remaining blocker is dependency reconciliation, not an unresolved
behavioral choice.
