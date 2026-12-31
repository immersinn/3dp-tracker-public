## 0. Start
- [x] 0.1 Check out change and mark as in progress

## 1. Verify API client
- [x] 1.1 Confirm `updateNode(id, patch)`, `createEdge`, `deleteEdge` exist in
        `tools/print-lineage-ui/src/api/client.ts`; add if missing (all three
        already exist — no client changes expected)

## 2. Edit mode
- [x] 2.1 Add an "Edit" button to each print card in `PrintLog.tsx`
- [x] 2.2 Add `editingId: string | null` state; clicking Edit sets it and
        populates form state from the card's current values (label, date,
        printer, actual_time, planned_time, result, notes), plus the
        print's current project/gcode file/spool selections derived from
        its existing edges
- [x] 2.3 On form submit in edit mode, call `PATCH /nodes/{editingId}` with
        a fully merged meta payload (existing meta spread, edited fields
        overlaid — the backend replaces `meta` wholesale, so omitted fields
        would otherwise be silently reset to defaults); on success clear
        `editingId` and refresh list
- [x] 2.4 "Cancel" in edit mode clears `editingId` and resets form without
        saving
- [x] 2.5 On submit in edit mode, diff the selected project/gcode file/spools
        against the print's original edges: delete edges that are no longer
        selected (`deleteEdge`) and create edges for new selections
        (`createEdge`) — `PRINTED_AS`/`PART_OF` are single edges (diff by
        id), `USED_SPOOL` is a list (delete-all-and-recreate on any change)

## 3. Print time validation
- [x] 3.1 On submit (create and edit), check that at least one of
        `actual_time_s` or `planned_time_s` is non-null and > 0
- [x] 3.2 If both are absent/zero, set an inline error state and show
        "Print time is required" near the time inputs; do not call the API

## 4. Missing-association confirmation dialog
- [x] 4.1 On submit (create and edit), after time validation passes, collect
        which of project, gcode file, spool are unset
- [x] 4.2 If any are missing, show a confirmation dialog: "This print has no
        [comma-separated list of missing items] — save anyway?"
- [x] 4.3 If user cancels, return to the form without saving
- [x] 4.4 If user confirms, proceed with the API call

## 5. Verify
- [x] 5.1 Start Docker stack — used an isolated compose stack (separate
        ports/project name/scratch data dir) rather than the shared
        `/lineage-docker up` instance, to avoid touching the real print
        library while it was already running
- [x] 5.2 Click Edit on a print card — confirm form pre-fills correctly
        (covered by automated RTL tests in `PrintLog.test.tsx`; no browser
        automation tool was available in this environment for a literal
        manual click-through)
- [x] 5.3 Change a field, save — confirm card reflects changes (automated
        tests + direct API smoke test confirming `PATCH /nodes/{id}` with
        merged meta preserves untouched fields like `photo_paths`)
- [x] 5.4 Submit create/edit with no time — confirm inline error appears and
        no API call is made (automated tests)
- [x] 5.5 Submit create/edit with a time but no associations — confirm
        confirmation dialog appears with correct missing-item list
        (automated tests)
- [x] 5.6 Cancel the dialog — confirm form stays open, no save occurs
        (automated tests)
- [x] 5.7 Confirm dialog — confirm save proceeds and card appears in list
        (automated tests)
- [x] 5.8 Change the project/gcode file/spool on an existing print, save —
        confirm the old edges are gone and new ones appear in the graph
        (automated test + direct API smoke test: created a `PRINTED_AS`
        edge, deleted it, created a new one to a different gcode file,
        confirmed via `GET /edges` only the new edge remains)

## 6. PR
- [x] 6.1 Commit changes on a `copilot/update-print-log-editing` branch
- [x] 6.2 Push and open PR to `dev`
