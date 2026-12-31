# Change: Add Print Lineage Tracker

## Why

3D printing projects generate a web of interdependent files — source links, CAD
files, sliced plates, gcode, docs, and actual print records — with no structured
way to trace lineage, reproduce a print, or search across projects. This adds a
graph-oriented lineage tracker as a standalone Python + React application.

## What Changes

- New capability: `print-lineage` — graph data model, Python backend, file
  scanner, React/Node.js frontend
- Node types: Project, SourceLink, CADFile, SlicedFile, PrinterProject,
  GCodeFile, DocFile, Print, FilamentSpool
- Edges encode derivation/membership: INCLUDES, REFERENCES, SPAWNED,
  DERIVED_FROM, SLICED_TO, PART_OF, EXPORTED_TO, DOCUMENTED_BY, PRINTED_AS,
  USED_SPOOL
- Metadata schemas per node type (filament, temps, slicer settings, print
  outcomes, etc.)
- File-system scanner maps files on disk into the graph (by path hash +
  directory conventions)
- Query interface: SQL over SQLite + natural-language tag search
- React UI: project entry, lineage navigation, file search

## Impact

- Affected specs: `print-lineage` (new)
- Affected code: new sub-project `tools/print-lineage/`
- No impact on existing Golden Triangle specs or code
- Standalone app; shares only project conventions (Python 3.11+, uv, Ruff)
