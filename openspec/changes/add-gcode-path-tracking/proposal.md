# Change: GCode File Path Tracking

## Why

GCodeFile nodes created via the browser "Browse…" shortcut in the Print Log
form always have `path: null`. This is a hard browser security constraint:
`input type="file"` only exposes `file.name` (the bare filename), never the
full filesystem path. As a result, the lineage graph and search results cannot
show where a file lives on disk, and it is impossible to distinguish two
different gcode files that share the same filename.

The backend file scanner (`POST /scan`) is fully implemented and returns full
paths for every file it finds, but there is no UI to invoke it or to accept its
suggestions. There is also no mechanism to retroactively add a path to an
existing browser-registered GCodeFile node.

## What Changes

### 1. Optional path field on new GCode registration (browse shortcut)
When a user browses for a gcode file and it does not match any existing node,
the "Register as new GCodeFile" prompt SHALL expand to include an optional
"Full path on disk" text input. Whatever the user types is sent as `path` in
the `POST /nodes` body. No backend changes are needed — `NodeCreate.path`
already exists.

### 2. Scan & backfill on a new Tools page
A new `/tools` route and nav entry SHALL be added. The Tools page SHALL contain
a "Scan Directory" panel where:
- The user enters a container-relative root path (e.g. `/data/3d-printer-learn/`)
- The frontend calls the existing `POST /scan {"root": "..."}` endpoint
- Results are listed with detected type, label, and full path
- For each suggestion the user can:
  - **Create node** — calls `POST /nodes` with `path`, `type`, `label`, and `meta`
  - **Link to existing** — matches by filename to an existing node and calls
    `PATCH /nodes/{id}` to set `path` (retroactive backfill)
  - **Skip** — ignores the suggestion

## Impact

- Affected specs: `print-lineage`
- Affected code:
  - `tools/print-lineage-ui/src/pages/PrintLog.tsx` — extend register inline
    prompt with optional path input
  - `tools/print-lineage-ui/src/pages/Tools.tsx` — new page (create)
  - `tools/print-lineage-ui/src/App.tsx` (or router file) — add `/tools` route
    and nav entry
  - `tools/print-lineage-ui/src/api/client.ts` — add `scanDirectory(root)` if
    not already present
- No backend changes — uses existing `POST /scan`, `POST /nodes`,
  `PATCH /nodes/{id}`

## Non-Goals

- Uploading or copying files to a managed server directory
- Resolving duplicate filenames (two different projects with the same
  `plate_1.gcode`) — deferred to a future change
- Path validation or existence checking on the backend
- Auto-scanning on startup or on a schedule
