# Change: Bulk Planned Board Import

## Status

**Blocked pending reconciliation and delivery of `add-gcode-path-tracking`.**
That active change owns the current scanner-facing UI, file-path registration
flow, and `/scan` integration. This proposal must be reconciled with its
delivered API and UI before implementation begins; the stricter bulk-import
rules below are intentional and must not be weakened to match the current
unrestricted scanner behavior.

## Why

ProjectDetail currently creates one PlannedBoard at a time. A user who already
has a server-visible directory of sliced `.gcode` outputs must repeatedly pick
files, choose a master, and submit individual forms. That is slow and makes
partial plans easy to create when a later file, path, or provenance validation
fails.

The system needs a reviewable batch workflow that is safe for existing lineage:
it must discover only the intended files, let the user correct board details,
reuse only the same canonical file path, and either commit the complete batch or
commit nothing.

## What Changes

- Add a preview/confirm bulk-import workflow from the lifecycle build-plan
  surface, scoped to exactly one selected BuildPart.
- Scan the selected server-visible directory non-recursively for `.gcode`
  regular files only, in deterministic preview order.
- Let the user choose one default producing SlicedFile master for the batch and
  override that master per row, provided every selected master is already
  referenced by the target BuildPart.
- Show every discovered row selected by default. Rows remain editable and can
  be unchecked, but users cannot add arbitrary rows or change the discovered
  path.
- Reuse an existing GCodeFile only when its canonical path exactly matches the
  discovered file. A same-label file at another path remains a distinct
  GCodeFile.
- Add one backend atomic commit operation that creates or reuses GCodeFiles,
  creates PlannedBoards, writes `REQUIRES_BOARD` and `TARGETS`, and creates or
  reuses the matching `EXPORTED_TO` provenance links consistently.
- Append PlannedBoard sequences after the current maximum in deterministic
  preview order. Unchecked rows do not consume sequence numbers.
- Require a client idempotency key so a retry returns the prior successful
  result rather than duplicating boards. Reuse of a key with a different
  request is rejected.
- Enforce configured scan-root containment for the source directory and every
  discovered path, including canonical/symlink resolution; traversal and
  out-of-root paths are rejected by the backend.

## Impact

- **Affected capabilities:** `print-lineage` scanner and API contracts;
  `make-project-lifecycle` planned-board creation and ProjectDetail UX.
- **Backend:** add constrained bulk discovery and preview/commit service
  operations, request/response models, transactional validation, durable
  idempotency handling, and scan-root security checks. Existing individual
  node and PlannedBoard endpoints remain supported.
- **Frontend:** extend `ProjectDetail`, the lifecycle API client, and related
  tests with a preview/confirm editor. Integrate with, but do not duplicate,
  the file-path behavior delivered by `add-gcode-path-tracking`.
- **Persistence:** implementation will need a migration-compatible durable
  `bulk_planned_board_requests` table storing idempotency key, target
  BuildPart, request fingerprint, successful response JSON, and timestamps.
  Add it through the repository's normal SQLite migration/backup process.
- **Delivery:** implementation must use an isolated `copilot/*` or
  `feature/*` worktree, push the branch, and open a PR targeting `dev`.

## Fixed Decisions

1. The selected source directory is server-visible, is scanned
   non-recursively, and yields only regular `.gcode` files.
2. One target BuildPart is selected for a batch.
3. One default SlicedFile master is selected for the batch; a row may override
   it only with another master referenced by that BuildPart.
4. GCode identity for reuse is canonical exact path plus `GCodeFile` type, never
   label, filename, timestamp, or directory heuristics.
5. All discovered rows start selected and editable. Unchecking is allowed;
   adding arbitrary rows is not.
6. Preview is read-only. Commit is one backend transaction, with rollback on
   any validation, conflict, or persistence failure.
7. Sequence assignment is append-only and deterministic in preview order.
8. Scan roots are an explicit backend allowlist. No endpoint in this change
   accepts `..`, symlink escapes, or paths outside that allowlist.
9. Successful commit idempotency is stored in a dedicated
   `bulk_planned_board_requests` SQLite table in the same transaction as graph
   writes. The key is unique; the record binds it to BuildPart and canonical
   request fingerprint.

## Non-Goals

- Recursive project-wide scanning, automatic startup/scheduled scans, or
  changes to the semantics of the generic `/scan` endpoint.
- Uploading, copying, moving, renaming, or deleting files.
- Creating BuildParts, Projects, SlicedFiles, or non-GCode nodes as part of the
  batch.
- Editing an existing GCodeFile's label or metadata merely because a scan
  finds the same path.
- Importing files that are not present in the preview, or allowing arbitrary
  manually-entered rows.
- Replacing individual PlannedBoard creation, ad-hoc Print Log entry, or
  lineage traversal.
- Resolving two different files with the same label as one artifact.

## Open Decisions

There are no unresolved product or persistence decisions for implementation.
The blocker is delivery/reconciliation of `add-gcode-path-tracking`, not a
request for different behavior. If its delivered API differs, the
implementation plan must adapt at the boundary while preserving the fixed
decisions above.
