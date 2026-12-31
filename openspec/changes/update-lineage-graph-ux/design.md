## Context

`LineageGraph` converts each incoming API `SubGraph` through dagre and replaces
its React Flow node state in an effect. Updating the parent `subgraph` for an
incremental expansion would therefore move every node, including nodes the
user dragged. The current proposal's parent-level merge cannot satisfy its own
position-preservation requirement.

The component is used both by the main Lineage page and by Project Detail.
Only the main page is in scope for expansion.

`update-print-lineage-provenance` is a prerequisite topology/audit change.
Canonical execution data is `SlicedFile --EXPORTED_TO--> GCodeFile
--PRINTED_AS--> Print`, and a PlannedBoard targets that GCodeFile. Its
backfill adds only structurally proven source edges; it leaves direct prints
and board targets unchanged. Records without one proven source or with a
different existing source remain audit findings. Its post-review atomic
planned-print execution-update/pagination hardening is delivered and validated
and does not change this topology contract. This UX change consumes
the API graph as returned and neither infers, reorients, nor repairs those
relationships.

## Goals / Non-Goals

**Goals**

- Preserve existing React Flow node objects, positions, and viewport during an
  incremental expansion.
- Keep API calls and user-facing error handling in the page.
- Keep graph reconciliation and positioning in the graph/layout layer.
- Preserve full dagre layout when the selected root or depth changes.
- Make expansion logic deterministic and directly testable.

**Non-Goals**

- Persisting expansions outside the current main Lineage page view.
- Re-running full-graph layout after an expansion.
- Adding expansion to Project Detail.
- Changing API traversal behavior.

## Decisions

### 1. Async page callback, graph-owned merge

`LineageGraph` will accept an optional callback with this logical contract:

```ts
onExpandNode?: (node: ApiNode) => Promise<SubGraph | null>
```

The main Lineage page implements the callback with `getLineage(node.id, 1)`.
It catches failures, shows the repository-standard error toast, and returns
`null`. Project Detail omits the prop, so no expansion is enabled there.

After React Flow reports a double-click, `LineageGraph` resolves the API node,
awaits the callback, and merges a non-null result into its internal node and
edge state. This split keeps network concerns out of the graph component while
keeping position-sensitive reconciliation beside the React Flow state.

### 2. Local topology translated around the clicked node

The depth-1 response is converted with the existing dagre layout helper. The
clicked node's local dagre position is aligned to its current canvas position,
and that translation is applied only to unseen nodes. Existing node objects
are retained unchanged.

Before accepting a new position, the helper checks it against existing and
already-added node rectangles. A collision shifts the candidate right by one
fixed horizontal spacing step until the rectangle is free. Edges are merged
separately by edge id.

This preserves the local parent/child relationship where space permits while
guaranteeing that newly added nodes do not stack on visible nodes.

### 3. Replacement updates invalidate expansions

The existing `subgraph` prop effect remains the replacement path for root and
depth changes: it performs full dagre conversion and replaces internal graph
state. The component tracks a replacement generation. An expansion captures
the current generation before awaiting the callback and discards its result if
the generation changed.

Incremental expansion does not call a viewport API or trigger `fitView`.

### 4. One shared complete-inventory helper

`GET /nodes` defaults to 100 rows and accepts at most 1000 per request.
Project Detail and Print Log already contain equivalent 1000-row pagination
loops, while Lineage still calls `getNodes()` once. Move the proven loop into a
typed API-client `getAllNodes(type?)` helper and use it in all three pages.

The helper requests pages until a page contains fewer than 1000 nodes. A page
failure rejects the complete request; callers must not retain or present a
partial inventory as complete. This is a frontend consolidation only and does
not alter the API contract.

### 5. Deterministic selector derivation and filtering

`Lineage.tsx` derives type choices and grouped options from a copied collection,
preferably with `useMemo`. It first applies the selected type and a trimmed,
case-insensitive label substring, then groups and sorts. Group order uses type,
and option order uses case-insensitive label, exact label, then id. The existing
option value and display string do not change.

Filters narrow candidates; they are not navigation actions. They never mutate
`selectedId` or `subgraph`. If the selected node is outside the filtered
candidate set, include it so the native select retains a valid selected option.
Native substring matching is intentionally used instead of a fuzzy-search
dependency until usage demonstrates a need for ranking or typo tolerance.

### 6. Expansion replaces built-in double-click zoom

React Flow enables `zoomOnDoubleClick` by default. On the main Lineage page,
the same gesture is reserved for expansion, so `LineageGraph` sets
`zoomOnDoubleClick={!onExpandNode}`. Project Detail does not provide
`onExpandNode` and therefore retains its existing zoom behavior.

Without this setting, a successful or failed expansion attempt would also
change the viewport and violate the position/viewport preservation
requirement.

## Risks / Trade-offs

- **Local layout can be less globally optimal than a full relayout.** This is
  accepted because preserving the user's arrangement is the primary goal.
  Collision shifting prevents unreadable stacking.
- **Async responses can arrive out of order.** Functional state updates and id
  deduplication allow independent expansions to merge safely; the replacement
  generation prevents responses from contaminating a newly selected graph.
- **Native select rendering differs by browser.** Tests assert semantic
  optgroup/option order rather than browser-specific styling.
- **Large inventories require multiple requests.** The 1000-row page size
  minimizes round trips, and a failed page rejects the full load so the UI
  never silently hides newer nodes.
- **Retaining a filtered-out selection adds one apparent exception to the
  filters.** This is intentional because filters discover a new root; they do
  not implicitly navigate away from the current root.
- **The lineage data model has a separate provenance backfill.** This proposal
  does not redefine `EXPORTED_TO` or `PRINTED_AS`.
  `update-print-lineage-provenance` is the required precursor so UX acceptance
  uses the intended `SlicedFile`/`GCodeFile`/`Print` topology. The API remains
  authoritative for unresolved audit records; this change does not synthesize
  source edges.

## Testing

- API-client and page tests cover complete pagination, page termination,
  grouping, deterministic sorting, combined filtering, selection preservation,
  load/no-match states, depth-1 API calls, and error feedback.
- Component tests cover node mapping, async merge, duplicate no-op behavior,
  replacement-generation invalidation, and disabling built-in double-click
  zoom only for expandable graphs. Mock React Flow at the component boundary
  for these interaction/prop assertions; do not add global DOM measurement
  polyfills solely for this change.
- Pure layout helper tests cover id deduplication, position preservation,
  translated placement, and collision shifting.
- Manual verification covers dragged positions and viewport preservation,
  which are costly to prove completely in jsdom.

## Migration Plan

No data or API migration is required. Removing the optional callback from the
main Lineage page restores the prior non-expandable behavior.

## Open Questions

The graph UX behavior is fully decided. Implementation begins only after
`update-print-lineage-provenance` is delivered and this proposal is approved.
