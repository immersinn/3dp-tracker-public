## 0. Start
- [ ] 0.1 Check out change and mark as in progress
- [ ] 0.2 **BLOCKED:** Reconcile the delivered `add-gcode-path-tracking` scanner,
      path-registration, and Tools UI contracts with this proposal.
- [ ] 0.3 Do not begin product implementation until `add-gcode-path-tracking`
      is delivered/reconciled and its resulting API is confirmed.

## 1. Contract and architecture
- [ ] 1.1 Confirm the canonical `print-lineage` and
      `make-project-lifecycle` requirements remain the source of truth.
- [ ] 1.2 Define typed preview, row-edit, commit, result, error, and
      idempotency contracts without changing existing individual CRUD
      semantics.
- [ ] 1.3 Define and migrate `bulk_planned_board_requests` with unique
      idempotency key, BuildPart id, canonical request fingerprint, successful
      response JSON, and timestamps
- [ ] 1.4 Document the configured scan-root source, canonicalization rules,
      symlink policy, and preview snapshot/fingerprint validation.

## 2. Secure constrained discovery
- [ ] 2.1 Add a non-recursive scanner mode that considers regular `.gcode`
      files directly under the selected directory and orders them
      deterministically.
- [ ] 2.2 Validate the source directory and every candidate's canonical path
      against configured scan roots before returning a preview.
- [ ] 2.3 Ensure traversal, symlink escape, missing directory, unreadable
      directory, and out-of-root paths produce explicit errors and no writes.
- [ ] 2.4 Preserve the generic `/scan` behavior unless reconciliation with
      `add-gcode-path-tracking` explicitly supersedes it.

## 3. Atomic backend operation
- [ ] 3.1 Add preview and commit endpoints scoped to one BuildPart, with
      server-side validation that the BuildPart and selected SlicedFile masters
      exist and have the required types/REFERENCES relationships.
- [ ] 3.2 Revalidate the preview rows, canonical paths, selected states, labels,
      notes, and per-row master overrides at commit time.
- [ ] 3.3 In one transaction, reuse/create exact-path GCodeFiles, create
      PlannedBoards, write `REQUIRES_BOARD` and `TARGETS`, and reuse/create
      matching `EXPORTED_TO` provenance links.
- [ ] 3.4 Reject conflicting existing provenance, duplicate sequences, stale or
      tampered previews, invalid row additions, and idempotency-key payload
      mismatches before mutation.
- [ ] 3.5 Append sequences in preview order and persist the successful result
      with the idempotency key in the same transaction.
- [ ] 3.6 Roll back all graph and idempotency writes on any validation,
      constraint, or unexpected persistence failure; return stable typed errors.
- [ ] 3.7 Synchronize the in-memory graph only after the transaction commits.

## 4. Preview and confirm UX
- [ ] 4.1 Add a ProjectDetail entry point that selects exactly one BuildPart and
      opens the bulk-import workflow.
- [ ] 4.2 Provide a server-visible directory field and a default producing
      SlicedFile master selector limited to masters referenced by that part.
- [ ] 4.3 Render every discovered `.gcode` row selected by default, in preview
      order, with exact-path reuse/new status and scanner metadata.
- [ ] 4.4 Make selected state, planned-board label, notes, and producing master
      editable; keep path, row identity, and discovered file metadata
      read-only.
- [ ] 4.5 Allow rows to be unchecked but provide no add-row control. Preserve
      edits when preview/commit validation reports an error.
- [ ] 4.6 Provide a confirmation summary showing selected count, reused/new
      GCodeFiles, masters, and assigned sequence range before commit.
- [ ] 4.7 Send a fresh idempotency key per user-intended commit and handle a
      retry by rendering the prior result without duplicating boards.
- [ ] 4.8 Refresh ProjectDetail's build plan and node inventories only after a
      successful commit.

## 5. Duplicate, provenance, and error handling
- [ ] 5.1 Add coverage for exact canonical path reuse and same-label/different-
      path distinctness.
- [ ] 5.2 Add coverage for same-source provenance reuse, conflicting source
      rejection, and preservation of existing canonical board targets.
- [ ] 5.3 Add coverage for all-or-nothing rollback, stale preview rejection,
      invalid master overrides, and empty/all-unchecked selections.
- [ ] 5.4 Add coverage for first successful idempotent commit, safe retry, and
      same-key/different-payload rejection.
- [ ] 5.5 Surface actionable client errors for invalid roots, out-of-root paths,
      conflicts, stale previews, and transaction failures without success-shaped
      fallbacks.

## 6. Tests and documentation
- [ ] 6.1 Add focused backend unit/API tests for scanner, security, preview,
      transaction, idempotency, and graph synchronization behavior.
- [ ] 6.2 Add focused frontend/API-client tests for editor defaults, row edits,
      selection restrictions, confirmation, errors, and retry behavior.
- [ ] 6.3 Update user-facing lifecycle documentation with preview/confirm
      behavior and the configured-root restriction.
- [ ] 6.4 Update API/developer documentation with request contracts,
      transaction guarantees, and idempotency semantics.

## 7. Delivery
- [ ] 7.1 Run the smallest relevant backend and frontend test suites plus
      strict OpenSpec validation.
- [ ] 7.2 Verify the idempotency migration is scoped to its dedicated table
      and no `TODO.md` or unrelated active change is modified.
- [ ] 7.3 Commit on the required worktree branch with the Copilot co-author
      trailer, push, and open a PR targeting `dev`.
