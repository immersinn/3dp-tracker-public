## 0. Start
- [ ] 0.1 Check out change and mark as in progress

## 1. API client
- [ ] 1.1 In `tools/print-lineage-ui/src/api/client.ts`, add (or verify)
        `scanDirectory(root: string): Promise<ScanSuggestion[]>` that calls
        `POST /scan {"root": root}`
- [ ] 1.2 Add or verify `ScanSuggestion` type: `{ path: string, detected_type: string, label: string, meta: Record<string, unknown> }`

## 2. Path field on GCode registration (PrintLog.tsx)
- [ ] 2.1 Extend the "unmatched" browse state in `handleBrowse` to include a
        `pathInput: string` field in component state (default `""`)
- [ ] 2.2 In the "Register as new GCodeFile" inline prompt, add an optional
        text input: "Full path on disk (optional)" bound to `pathInput`
- [ ] 2.3 In `handleRegisterGCode`, include `path: pathInput || undefined` in
        the `POST /nodes` body when `pathInput` is non-empty
- [ ] 2.4 Clear `pathInput` when the browse state is reset

## 3. Tools page
- [ ] 3.1 Create `tools/print-lineage-ui/src/pages/Tools.tsx`
        — page with a "Scan Directory" panel
- [ ] 3.2 Panel contains: a text input for root directory path, a "Scan" button,
        and (after scan) a result list
- [ ] 3.3 On "Scan" click, call `scanDirectory(root)` and display results;
        show a loading state while pending; show an error if `POST /scan`
        returns 400 (invalid directory)
- [ ] 3.4 Each result row shows: detected type badge, label, full path
- [ ] 3.5 Each result row has three actions:
        - **Create node** — `POST /nodes` with `{ type, label, path, meta }`
        - **Link to existing** — inline dropdown of existing nodes of the same
          type filtered by label match; selecting one calls
          `PATCH /nodes/{id}` with `{ path }`
        - **Skip** — removes the row from the result list
- [ ] 3.6 After Create/Link, mark the row as done (green checkmark, disable actions)

## 4. Routing and nav
- [ ] 4.1 Add `/tools` route in `App.tsx` (or wherever routes are defined)
        pointing to `Tools`
- [ ] 4.2 Add "Tools" nav link in the sidebar/navbar

## 5. Verify
- [ ] 5.1 Start Docker stack (`/lineage-docker up`)
- [ ] 5.2 Browse for an unmatched gcode file — confirm path input appears;
        enter a path, register — confirm GCodeFile node shows path in NodeCard
        and Search
- [ ] 5.3 Navigate to `/tools`, enter the `/data` mount path, click Scan —
        confirm results list shows files with types, labels, paths
- [ ] 5.4 Click "Create node" on an unregistered file — confirm node created
        and row marked done
- [ ] 5.5 Click "Link to existing" on a file matching a browser-registered
        node — confirm the node's path is updated
- [ ] 5.6 Enter an invalid directory path — confirm error message shown

## 6. PR
- [ ] 6.1 Commit changes on a `claude/add-gcode-path-tracking` branch
- [ ] 6.2 Push and open PR to `dev`
