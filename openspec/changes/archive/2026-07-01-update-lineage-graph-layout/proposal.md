# Change: Lineage Graph Topology-Aware Layout and Directed Arrows

## Why

The lineage graph currently positions nodes by array index in a naive 4-column
grid (`(i % 4) * 200`, `floor(i/4) * 120`). This has two visible bugs:

1. **Edge anchor inversion** — React Flow auto-selects the nearest anchor side
   based on geometric proximity. When a parent node lands below its child
   (random grid order), edges attach to the top of the parent and bottom of
   the child — the opposite of what the lineage direction implies.

2. **No visual directionality** — Without a topology-aware layout, nodes do not
   reflect graph depth. The derivation flow (e.g. SourceLink → CADFile →
   GCodeFile → Print) is visually indistinguishable from an unordered scatter.

## What Changes

- **Install `@dagrejs/dagre`** — lightweight, the `@xyflow/react` docs recommend
  it; no other layout lib needed.
- **Add `applyDagreLayout(nodes, edges)` helper** in `LineageGraph.tsx` that
  runs dagre in `TB` (top-to-bottom) direction and returns nodes with:
  - `position` derived from dagre's computed `x`/`y`
  - `sourcePosition: Position.Bottom`
  - `targetPosition: Position.Top`
- **Replace index-based layout** in `toRFNodes()` with dagre output.
- **Add `markerEnd: { type: MarkerType.ArrowClosed }`** to all edges for
  unambiguous directional arrows.

## Impact

- Affected specs: `print-lineage`
- Affected code:
  - `tools/print-lineage-ui/src/components/LineageGraph.tsx`
  - `tools/print-lineage-ui/package.json`
  - `tools/print-lineage-ui/pnpm-lock.yaml`
- No backend changes required.
- No conflict with `update-lineage-graph-ux` (covers double-click expand +
  dropdown sorting — orthogonal concerns).
