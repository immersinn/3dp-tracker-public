# Change: Project Detail Page Enhancements

## Why

The Projects page and Project Detail page are missing basic CRUD completeness
and navigability that users need after creating their first few projects:
project names cannot be corrected without touching the DB directly, projects
cannot be deleted, the projects list gives no visual signal of status at a
glance, and the detail view shows only direct (1-hop) edges rather than the
full print lineage users came to see.

## What Changes

### 1. Editable project name

- `ProjectDetail.tsx`: The existing Edit form currently only patches `meta`.
  Extend it to include a `label` field (pre-filled with `project.label`).
- On save, call `updateNode(id, { label, meta })` — `updateNode` accepts
  `Partial<Node>`, which includes `label`.

### 2. Delete project

- `ProjectDetail.tsx`: Add a "Delete project" button (styled destructively,
  e.g. red border/text) below the edit section.
- On click, show an inline confirm prompt ("Delete this project? This cannot
  be undone.") with Cancel and Confirm buttons.
- On confirm, call `deleteNode(id)` (already in the API client) and navigate
  back to `/projects`.
- No backend changes needed — `DELETE /nodes/{id}` already exists.

### 3. Status-colored project cards on the Projects list

- `Projects.tsx` already fetches `ProjectStatusOption[]` and loads edges per
  project, but does not use status for coloring.
- `NodeCard.tsx`: Add an optional `statusColor?: string` prop. When provided,
  override the default type-based border/background with the status color.
- `Projects.tsx`: Derive a status color from `project.meta.status`:
  - `planned` → gray (`bg-gray-100 border-gray-400`)
  - `in_progress` → indigo (current default — keep it)
  - `blocked` → red (`bg-red-100 border-red-400`)
  - `paused` → yellow (`bg-yellow-100 border-yellow-400`)
  - `complete` → green (`bg-green-100 border-green-400`)
  - unknown/absent → current indigo default

### 4. Project lineage in the detail view

- `ProjectDetail.tsx`: Below the Printer Projects / Source Links / Documents
  sections, add a "Lineage" section.
- Use the existing `LineageGraph` component with the project node as root and
  a fixed depth of 5. Note: `INCLUDES` is an organizational edge excluded from
  lineage traversal, so PrinterProjects won't appear; the graph shows any
  derivation-type connections directly on the project node.
- Wire `onNodeClick` to display a `NodeCard` below the graph (same pattern
  as `Lineage.tsx`).
- No backend changes — `GET /nodes/{id}/lineage?depth=5` already works.

## Impact

- Affected specs: `print-lineage` (Projects UI requirements)
- Affected code:
  - `tools/print-lineage-ui/src/pages/Projects.tsx`
  - `tools/print-lineage-ui/src/pages/ProjectDetail.tsx`
  - `tools/print-lineage-ui/src/components/NodeCard.tsx`
- No backend changes.
- No new dependencies.
- Blocked on: none

## Non-Goals

- No bulk delete or project archiving.
- No confirmation email or undo for delete.
- No user-configurable status color scheme.
- No animation for the lineage section.
