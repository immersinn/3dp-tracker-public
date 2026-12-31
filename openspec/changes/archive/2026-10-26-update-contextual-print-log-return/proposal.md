# Change: Return Contextual Print Logging to Project

## Why

A user who starts Print logging from a PlannedBoard on Project Detail is taken
to the generic Print Log and remains there after a successful save. Returning
to the owning Project after that contextual workflow completes reduces
navigation friction, while generic creation and editing should retain their
current in-place behavior.

## What Changes

- After every mutation for a successful **new** board-targeted Print completes,
  navigate to the Project identified by the resolved PlannedBoard context.
- Construct the destination only from the backend-returned `project_id`; do not
  accept an arbitrary caller-provided URL or `returnTo` value.
- Keep a failed contextual save on the form with existing error feedback.
- Keep generic/ad-hoc Print creation and all Print edit saves in the Print Log.
- Add routed frontend coverage for success, mutation failure, edit, generic,
  and missing-project-context cases.

## Impact

- **Affected capability:** `print-lineage`
- **Affected code:**
  `tools/print-lineage-ui/src/pages/PrintLog.tsx`
- **Affected tests:**
  `tools/print-lineage-ui/src/pages/PrintLog.test.tsx`
- No backend, API, graph, database, dependency, or migration change.

## Non-Goals

- A general-purpose return URL, browser-history policy, or server redirect.
- Redirecting failed saves, Print edits, or generic Print Log entries.
- Changing Print/PlannedBoard provenance, completion, validation, or mutation
  ordering.
