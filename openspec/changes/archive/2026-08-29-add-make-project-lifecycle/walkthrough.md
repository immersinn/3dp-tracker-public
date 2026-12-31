# Manual UI Walkthrough: Build Planning (Parts, Boards, Burndown)

A step-by-step set of activities for manually exercising the
`add-make-project-lifecycle` build-planning feature in the UI. Each activity
lists steps to perform and the expected outcome to confirm. No time/date
estimates — just steps and checks.

Use `sample-project-test.md` in this same directory for real sample data
(`cc3d-dryer-stack`) if you want to walk through with realistic files instead
of made-up names.

---

## Activity 1 — Create a project

1. Go to **Projects** and create a new project (e.g. "CC3D Dryer Stack").
2. Open the project detail page.

**Expected:** project heading shows the new name; a **Build Plan** section
appears below the project summary, showing `0 / 0` parts and `0 / 0` boards.

---

## Activity 2 — Create build parts

1. In the Build Plan section, click **+ Add build part**.
2. Create a part named "Rollers" (optionally add a description/notes).
3. Repeat to add a second part, e.g. "Doors".
4. Confirm the single-part case also works: create a project with only one
   part and no others.

**Expected:** each part appears as its own card with `0 / 0 boards complete`;
the project-level part/board totals update to reflect the new parts.

---

## Activity 3 — Reference 3mf master files on a part

This exercises the `BuildPart --REFERENCES--> SlicedFile` relationship: 3mf
masters are informational context on a part, not individually completable.

1. On the "Rollers" part card, click **+ Add master**.
2. Use the **Browse…** button to pick a `.3mf` file from disk that is **not**
   already in the graph (e.g. a Rollers master file).
3. Confirm the "not in graph" message and **Register as new SlicedFile** link
   appear; click it.
4. Click **Add master** to link the newly-registered `SlicedFile` to the
   part.
5. Repeat on a different part using an **existing** `SlicedFile` selected
   directly from the dropdown (no browse/register needed).
6. On a part with 2+ masters (e.g. mirroring "Spool Warehouse Upgrade" in the
   sample data), add both masters.
7. Click the **×** on one of the "Master: …" chips to remove a reference.

**Expected:**
- Registering shows "Registering…" then "✓ &lt;filename&gt; matched".
- After **Add master**, a "Master: &lt;filename&gt;" chip appears on the part
  card.
- A part can carry 0, 1, or multiple master chips.
- Removing a chip deletes only that reference (verify others remain).
- Master references never appear as "boards" and are not counted in the
  `x / y boards complete` total.

---

## Activity 4 — Assign planned boards (.gcode) to a part

This exercises the corrected `PlannedBoard --TARGETS--> GCodeFile` model —
each planned board targets one actual per-plate `.gcode` file, not the `.3mf`
master.

1. On the "Rollers" part card, click **+ Add board**.
2. Use **Browse…** to pick a `.gcode` file not yet in the graph; confirm the
   register link appears, click it.
3. Click **Add board** to create the planned board (sequence auto-assigned).
4. Add a second and third board the same way (or by selecting existing
   `GCodeFile`s from the dropdown once registered).
5. Reorder boards using the ↑ / ↓ buttons; confirm sequence numbers swap.
6. Delete a board using its **Delete** button.

**Expected:**
- Board rows show the `.gcode` filename (not a `.3mf` name).
- Sequence numbers are explicit and reorder correctly.
- Deleting a board removes it and updates the part's `x / y` count.
- A part can have boards with **zero** master references (not yet sliced)
  and a master can have **zero** boards yet (not sliced) — both should be
  representable without errors.

---

## Activity 5 — Log a print against a planned board

1. From a pending board's row, click **Log print**.
2. Confirm the contextual banner shows the planned board, part, and project
   context (read-only).
3. Fill in actual print time, date, and filament spool(s); submit with the
   default `result = success`.
4. Return to the project detail page.

**Expected:**
- The board flips to **Done** and shows "Completed by &lt;print label&gt;".
- The part's `x / y boards complete` count increments.
- The project-level board/part totals update.

---

## Activity 6 — Failed/partial prints do not complete a board

1. Click **Log print** on a different pending board.
2. Submit with `result = fail` or `result = partial`.

**Expected:** the board **remains Pending**; the failed/partial print is
still visible in the print history (not silently discarded).

---

## Activity 7 — Repeated copies of the same board

1. On a part, add **two** separate `PlannedBoard` entries that both target
   the **same** `GCodeFile` (simulating "I need to print this plate twice").
2. Log one successful print against the first entry.

**Expected:** only the board tied to that print flips to Done; the second
entry (same `.gcode` target) remains Pending until it independently gets its
own successful print.

---

## Activity 8 — Log a standalone (non-board) print

1. Go to the Print Log page directly (not via a "Log print" link).
2. Create a new print log entry the normal way (select project, gcode,
   spool(s), etc.) with no planned-board context.

**Expected:** the original generic print-log flow is unchanged; no planned
board is affected, and the print appears in the print list without a planned
board badge/context.

---

## Activity 9 — Verify burndown math

1. With a project containing multiple parts in various states of
   completion, confirm on the project detail page:
   - Each part's `complete_boards / total_boards` is correct.
   - The project-level totals equal the sum across parts.
2. Add a new pending board to a completed part and confirm the part's status
   reverts from fully-complete to partially-complete.

**Expected:** all counts are internally consistent and update immediately
after any board add/complete/delete action.

---

## Activity 10 — Verify lineage exclusion

1. Open the **Lineage** view for the project (or for a `BuildPart` /
   `PlannedBoard` node if directly reachable).
2. Confirm planning-only edges — `REALIZED_BY`, `REQUIRES_BOARD`, `TARGETS`,
   `SATISFIES_PLAN`, and `REFERENCES` — do **not** appear in or distort the
   lineage graph.

**Expected:** the lineage graph continues to show only artifact-provenance
relationships (e.g. `SlicedFile -> GCodeFile -> Print`), unaffected by the
build-planning layer.

---

## Known limitations to be aware of while testing

- Deleting a `GCodeFile` or `SlicedFile` that is still targeted/referenced by
  a `PlannedBoard`/`BuildPart` is **not blocked** — the board/reference will
  simply show a missing/null target afterward. This is a documented, accepted
  limitation (see `design.md`), not a bug.
- Standalone (non-board) print logs do **not** currently link back to a
  `GCodeFile`/`SlicedFile` in any new way beyond what already existed before
  this change — that question is explicitly deferred (see `design.md`).
- The GCode/SlicedFile picker dropdowns (`getNodes('GCodeFile')`,
  `getNodes('SlicedFile')`) fetch only the first page (`/nodes` defaults to
  100 results, no pagination is wired up in the UI yet). Once a graph
  accumulates more than 100 nodes of a given type, valid targets can
  silently disappear from the pickers. Flagged for a follow-up change to add
  pagination/search (or a purpose-built "selectable options" endpoint) — not
  addressed in this pass to avoid an API-contract change outside the
  reviewed scope.
