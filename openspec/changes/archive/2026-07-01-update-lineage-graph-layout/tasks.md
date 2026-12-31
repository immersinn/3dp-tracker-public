## 0. Start
- [x] 0.1 Check out change and mark as in progress

## 1. Dependencies
- [x] 1.1 Add `@dagrejs/dagre` to `tools/print-lineage-ui/package.json`
      — `@types/dagre` (also originally proposed) was skipped (n/a):
        `@dagrejs/dagre` ships its own bundled types
        (`dist/types/index.d.ts`), and `@types/dagre` targets the
        legacy `dagre` package, so it is unnecessary here.
- [x] 1.2 Run `pnpm install` in `tools/print-lineage-ui/` to update `pnpm-lock.yaml`

## 2. Layout Helper
- [x] 2.1 Add `applyDagreLayout(nodes, edges)` function in `LineageGraph.tsx`
        — runs dagre in `TB` direction, returns nodes with `position`,
          `sourcePosition: Position.Bottom`, `targetPosition: Position.Top`

## 3. Wire Layout
- [x] 3.1 Replace the index-based position logic in `toRFNodes()` with a call
        to `applyDagreLayout()`
- [x] 3.2 Add `markerEnd: { type: MarkerType.ArrowClosed }` to `toRFEdges()`

## 4. Verify
- [x] 4.1 Start Docker stack (`/lineage-docker up`)
      — ran an isolated copy of the stack (project `verify-lineage-layout`,
        ports 8002/5174, snapshotted DB) to avoid disturbing the
        already-running main-repo stack.
- [x] 4.2 Open lineage view — confirm nodes are arranged top-to-bottom by depth
      — verified on two real projects (3-node chain and a 10-node/4-branch
        graph); screenshots show GCodeFile → Print → Project ranked
        top-to-bottom in both cases.
- [x] 4.3 Confirm edge arrows point downward from parent to child
      — closed arrowheads visible above each child node in both screenshots.
- [x] 4.4 Confirm edge anchors attach to the bottom of source nodes and the top
        of target nodes
      — confirmed via zoomed screenshot crop.
- [x] 4.5 Confirm `fitView` still works after layout
      — both graphs auto-fit fully within the viewport on load.

## 5. PR
- [x] 5.1 Commit changes on a `claude/update-lineage-graph-layout` branch
- [x] 5.2 Push and open PR to `dev`
