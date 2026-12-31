## 0. Start
- [x] 0.1 Check out change and mark as in progress

## Status correction

The former checked tasks described a superseded inverse topology and unsafe
retargeting scope. Their completion marks do not carry forward. Only the
operational safety foundation below remains valid. The approved delivery is a
breaking API/model/database/graph/frontend/planning contract correction plus
the conservative migration; it is not migration-only work.

Tasks 1.1–1.4, 2.1, 3.1–3.6, and 4.1–4.5 describe the cross-layer correction
and post-review hardening that were delivered, independently reviewed, and
validated.

## 1. Correct approved execution and planning contracts
- [x] 1.1 Correct API, model, database, and graph validation to the approved
      `SlicedFile --EXPORTED_TO--> GCodeFile --PRINTED_AS--> Print` contract,
      including at most one SlicedFile source per GCodeFile
- [x] 1.2 Correct planned-board persistence and its client contract so
      board/source writes are atomic and support explicit or unambiguous master
      selection
- [x] 1.3 Correct the frontend and planning flows to select or display the
      canonical SlicedFile/GCodeFile/Print relationships without reorientation
- [x] 1.4 Cover the breaking API/model/database/graph/frontend/planning
      contract corrections with focused tests

## 2. Retain valid migration safety foundation
- [x] 2.1 Retain the read-only dry run, shared application lock, verified
      SQLite backup, transaction, rollback, and idempotency framework

## 3. Remediate approved provenance topology
- [x] 3.1 Replace inverse/retargeting migration behavior with additive
      `SlicedFile --EXPORTED_TO--> GCodeFile` backfill behavior
- [x] 3.2 Restrict source candidates to exactly one SlicedFile proven by the
      same BuildPart's `REQUIRES_BOARD → TARGETS` and `REFERENCES` paths
- [x] 3.3 Deduplicate shared GCodes/source edges; preserve missing, ambiguous,
      and differently sourced GCodes unchanged as audit findings with the
      nonzero unresolved status
- [x] 3.4 Cover unique addition, shared-GCode deduplication, idempotency,
      ambiguity/no-candidate/source-conflict preservation, transaction
      rollback, and HDRY before/after counts with migration tests
- [x] 3.5 Correct the CLI, data-model/workflow/README operator guidance,
      including the Project Detail-to-API/SQLite planned-board sequence flow;
      update the decision record, proposal/design/specs, and graph-UX topology
      references
- [x] 3.6 Run focused migration checks and strict OpenSpec validation

## 4. Post-review hardening
- [x] 4.1 Implement one atomic server operation for editing an existing
      Print's execution GCodeFile and final result; validate the proposed
      result/GCode pair before mutating either Print metadata or `PRINTED_AS`
      and preserve both exactly on validation or transaction failure
- [x] 4.2 Update the planned-print edit UI to use the atomic operation and
      validate backend and frontend coverage for target-matching successful
      edits, alternate-GCode failed/partial edits, result transitions, and
      rejected updates that retain the prior metadata and `PRINTED_AS` edge
- [x] 4.3 Confirm master-reference selection is rechecked inside the same
      planned-board write transaction, then run the focused race/rollback
      coverage
- [x] 4.4 Load complete paginated Project Detail and Print Log artifact
      inventories, including post-registration refreshes, so SlicedFile and
      GCodeFile selectors and linked artifacts are never truncated at an API
      page boundary; add focused coverage
- [x] 4.5 Make graph mutation-to-cache synchronization serialized and
      lifecycle advisory-lock cleanup exception-safe; preserve current graph
      data when competing mutation or startup operations fail
- [x] 4.6 Preserve project, plan, and spool association changes for
      metadata-only edits of legacy Prints without an execution edge
- [x] 4.7 Detect duplicate matching source edges as auditable migration
      conflicts and preserve them without mutation
- [x] 4.8 Re-run full backend and frontend quality gates, disposable SQLite
      HDRY rehearsal, strict OpenSpec validation, and independent code review
      after the post-review hardening
