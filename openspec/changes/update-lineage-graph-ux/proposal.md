# Change: Lineage Graph UX — Incremental Expansion and Grouped Root Selection

## Why

Two friction points on the main Lineage page slow down exploration:

1. Following a connection requires choosing a new root and replacing the
   current graph. This loses the user's current canvas arrangement.
2. The root selector requests only the API's default first page and lists those
   nodes in API order. Nodes after that page are absent, and finding a visible
   node becomes difficult as the graph grows.

The page needs a graph-native way to reveal immediate neighbors while
preserving the current view, plus a predictable root-node ordering.

## What Changes

### 1. Double-click to expand immediate neighbors

- Enable expansion only on the main `Lineage.tsx` page. The embedded graph on
  `ProjectDetail.tsx` keeps its current behavior.
- `Lineage.tsx` provides an async `onExpandNode` callback returning
  `Promise<SubGraph | null>`. It calls `getLineage(node.id, 1)`, shows an error
  toast and returns `null` on failure.
- `LineageGraph.tsx` wires React Flow's `onNodeDoubleClick`, resolves the
  clicked React Flow node to its API `Node`, awaits `onExpandNode`, and merges
  only a non-null returned subgraph into its existing React Flow node and edge
  state.
- Disable React Flow's built-in double-click zoom only when expansion is
  enabled, so one gesture does not both expand and change the viewport.
  Project Detail retains its current double-click zoom behavior.
- Existing nodes and edges are deduplicated by `id`. Their positions and the
  current viewport are preserved.
- New nodes use the depth-1 response's local dagre layout translated relative
  to the clicked node. If a translated node overlaps an existing node, it is
  shifted right in fixed increments until it has a free position.
- A root or depth change remains a replacement operation: it discards prior
  incremental expansions, runs the normal full dagre layout, and applies the
  existing initial `fitView` behavior.
- If an expansion request fails, show an error toast and leave the graph
  unchanged. If the root or depth changes while an expansion is in flight,
  ignore that stale response.

Keeping the API fetch in the page and the visual merge in `LineageGraph` is
intentional: the page owns API/error handling, while the graph component owns
the current React Flow positions needed to preserve the layout.

### 2. Load, group, filter, and search the root node selector

- Fetch all node pages explicitly instead of relying on the `GET /nodes`
  default limit. Reuse one paginated API-client helper and migrate the
  equivalent local helpers already used by Project Detail and Print Log.
- Build groups from a copied, filtered `allNodes` collection; do not sort or
  filter React state in place.
- Sort groups alphabetically by `node.type`.
- Sort nodes within each group by `node.label`, case-insensitively. Break equal
  case-insensitive labels by exact label and then `id` for deterministic
  output.
- Add an "All types" filter plus one option for every loaded node type.
- Add a text search that trims whitespace and matches labels
  case-insensitively by substring. Do not add a fuzzy-search dependency.
- Apply type and text filters together. Filtering must not clear or change the
  selected root or current graph; keep the selected option available when it
  does not match the current candidate filters.
- Show loading, load-failure, and no-matching-node states without presenting a
  partial first page as the full inventory.
- Render one `<optgroup label={type}>` per type. Preserve the existing
  placeholder, option value (`node.id`), and option text
  (`[node.type] node.label`).

## Impact

- Affected specs: `print-lineage`
- Affected code:
  - `tools/print-lineage-ui/src/pages/Lineage.tsx`
  - `tools/print-lineage-ui/src/pages/PrintLog.tsx`
  - `tools/print-lineage-ui/src/pages/ProjectDetail.tsx`
  - `tools/print-lineage-ui/src/api/client.ts`
  - `tools/print-lineage-ui/src/components/LineageGraph.tsx`
  - `tools/print-lineage-ui/src/lib/lineageLayout.ts`
  - Corresponding Vitest files for the page, component, and layout helper
- No backend, API contract, database, or dependency changes.
- The complete-inventory helper consolidates pagination logic already present
  in Project Detail and Print Log; it does not change their behavior.
- Required precursor: `update-print-lineage-provenance`. The canonical chain
  is `SlicedFile --EXPORTED_TO--> GCodeFile --PRINTED_AS--> Print`; its
  additive source-provenance backfill is not a graph-rendering concern and is
  specified separately. Canonical direct-print and board-target edges remain
  intact, while missing or ambiguous source evidence remains auditable.
- Precursor status: the provenance correction and its post-review atomic
  planned-print execution-update/pagination hardening are delivered and
  validated. They do not alter this UX change's topology contract.
  This change remains blocked on the predecessor's formal delivery/approval,
  then approval of this proposal, so implementation and visual acceptance use
  the final topology. Before implementation, its migration/audit must be
  reviewed: corrected records use only canonical edges, while unresolved,
  ambiguous, conflicting-existing-source, or malformed records remain audit
  findings.

## Non-Goals

- No expansion in the Project Detail embedded lineage graph.
- No collapse or removal of expanded nodes.
- No animation or automatic viewport refit after expansion.
- No persistence of expanded state across root/depth changes or page loads.
- No change to single-click behavior; it still selects a node and shows its
  `NodeCard`.
- No change to the lineage API or traversal semantics.
- No change to the predecessor's corrected `GCodeFile`, `SlicedFile`, `Print`,
  `SLICED_TO`, or `PRINTED_AS` semantics or persisted edges.
- No lineage-migration, residual-audit, or legacy-edge repair UI; those remain
  the responsibility of `update-print-lineage-provenance`.
