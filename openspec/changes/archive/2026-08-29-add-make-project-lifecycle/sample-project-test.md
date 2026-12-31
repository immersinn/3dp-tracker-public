# Sample Project for Manual/E2E Testing: CC3D Dryer Stack

## Corrected directory mapping

The real sample project directory does **not** match a simple
"one folder per component full of `.3mf` files" layout. It splits `.3mf`
master files and their sliced `.gcode` boards into separate locations:

```
data/3d-printer-learn/3dPrintFiles/cc3d-dryer-stack/
├── HDRY System/                                  # .3mf masters (5 sliced, 1 not yet)
│   ├── 023037_HDRY_System_V3__Doors.3mf
│   ├── 023113_HDRY_System_V3__Dryer__Extras.3mf
│   ├── 023022_HDRY_System_V3__Module_1.3mf
│   ├── 023030_HDRY_System_V3__Module_2.3mf
│   ├── 110520_HDRY_System_V3__AMS__Hydra__Rollers.3mf
│   └── 141256_HDry_Lite___Desicant_box__Print_File.3mf   (not yet sliced)
├── HDRY System - Spool Warehouse Upgrade/        # 2 masters, 1 component
│   ├── 084416_HDRY_System__Spool_Warehouse_option_v4.3mf
│   └── 084413_HDRY_System__Spool_Warehouse_option_v4__OS.3mf
├── HDRY SYSTEM - EXTERNAL POLYDRYER MOUNT/       # 1 master, not yet sliced
│   └── 112055_HDRY_System__External_Polydryer_Option_V2.3mf
└── sliced/                                       # .gcode boards, per component
    ├── doors/          (7 .gcode files)
    ├── dryer_extras/   (11 .gcode files)
    ├── module_01/      (22 .gcode files)
    ├── module_02/      (14 .gcode files)
    └── rollers/        (3 .gcode files)
```

**Real hierarchy**: `.3mf` = master slicer project file (planning-level
reference on a `BuildPart`, via the new `REFERENCES` edge — informational
only, not completable). `.gcode` = individual execution-ready plate sliced
from a `.3mf` master (the actual `PlannedBoard` target, via `TARGETS`). One
`.3mf` master routinely exports many `.gcode` boards.

## BuildPart -> SlicedFile master(s) -> PlannedBoard (.gcode) count mapping

| BuildPart (suggested name) | `SlicedFile` master(s) (`.3mf`) | # `PlannedBoard`s (`.gcode`) |
|---|---|---|
| Doors | `023037_HDRY_System_V3__Doors.3mf` | 7 |
| Dryer Extras | `023113_HDRY_System_V3__Dryer__Extras.3mf` | 11 |
| Module 1 | `023022_HDRY_System_V3__Module_1.3mf` | 22 |
| Module 2 | `023030_HDRY_System_V3__Module_2.3mf` | 14 |
| Rollers | `110520_HDRY_System_V3__AMS__Hydra__Rollers.3mf` | 3 |
| Desiccant Box | `141256_HDry_Lite___Desicant_box__Print_File.3mf` | 0 (not yet sliced — useful for testing the "master referenced, no boards yet" state) |
| Spool Warehouse Upgrade | `084416_..._v4.3mf` **and** `084413_..._v4__OS.3mf` (2 masters) | 0 (not yet sliced — useful for testing multi-master references on one part) |
| External Polydryer Mount | `112055_HDRY_System__External_Polydryer_Option_V2.3mf` | 0 (not yet sliced) |

## Recommended manual/E2E walkthrough order

1. **Rollers** — smallest fully-sliced set (1 master, 3 boards). Best first
   pass: exercises master-reference attach, board attach (browse/register new
   `GCodeFile`), logging a print, and burndown completion end-to-end quickly.
2. **Doors** — second pass, still small (7 boards), confirms the flow holds up
   with a slightly larger ordered queue.
3. **Desiccant Box** or **External Polydryer Mount** — confirms a `BuildPart`
   can reference a `SlicedFile` master with **zero** planned boards yet
   (burndown shows `0 / 0`, not an error).
4. **Spool Warehouse Upgrade** — confirms a `BuildPart` can reference
   **multiple** `SlicedFile` masters simultaneously.
5. **Module 1** / **Module 2** — larger sets (22 / 14 boards), useful as a
   burndown-count sanity/stress check rather than a full step-by-step
   walkthrough of every board.

Detailed step-by-step Playwright/manual test tasks using these files are
tracked separately (see `walkthrough.md` for the manual UI walkthrough; E2E
automation against this directory is scoped to a follow-up change per the
PR #15 scope-split decision recorded in `design.md`).
