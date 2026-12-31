## 0. Start
- [ ] 0.1 Check out change and mark as in progress

## 1. Complete, filter, and sort the root selector
- [ ] 1.1 Extract the proven 1000-row pagination loop from Project Detail and
      Print Log into a typed API-client `getAllNodes` helper, migrate those
      consumers, and load the Lineage inventory through the shared helper
- [ ] 1.2 In `Lineage.tsx`, derive node-type choices and filtered groups without
      mutating `allNodes`; sort groups by type and nodes by case-insensitive
      label, then exact label and id
- [ ] 1.3 Add an "All types" selector and trimmed, case-insensitive label
      substring search; combine both filters without changing `selectedId` or
      the current graph, and retain the selected option when filtered out
- [ ] 1.4 Render one `<optgroup label={type}>` per group while preserving the
      placeholder, selected value, option values (`node.id`), and current
      option text
- [ ] 1.5 Represent full-inventory loading, request failure, and no-match states
      without treating the API's default first page as complete

## 2. Add the expansion request contract
- [ ] 2.1 Add an optional async `onExpandNode(node)` prop to
      `LineageGraph.tsx` and wire React Flow's `onNodeDoubleClick` to the
      corresponding API node; set `zoomOnDoubleClick={!onExpandNode}` so the
      expansion gesture does not also zoom the main Lineage viewport
- [ ] 2.2 In `Lineage.tsx`, pass an expansion callback that calls
      `getLineage(node.id, 1)` and returns `Promise<SubGraph | null>`; return
      the result on success, or show an error toast and return `null` without
      changing the graph on failure
- [ ] 2.3 Guard asynchronous expansion so a response is ignored if the
      `subgraph` prop was replaced by a root or depth change while the request
      was in flight

## 3. Merge and position expanded graph data
- [ ] 3.1 Add testable helpers in `lineageLayout.ts` that deduplicate expanded
      nodes and edges by id while preserving existing React Flow objects
- [ ] 3.2 Position unseen nodes by translating the depth-1 dagre layout around
      the clicked node; shift overlapping candidates right by
      `NODE_WIDTH + 50px` increments until they do not overlap existing nodes
- [ ] 3.3 Merge successful expansion results into `LineageGraph`'s internal
      node and edge state without moving existing nodes, resetting the
      viewport, or invoking `fitView`
- [ ] 3.4 Keep root/depth replacements on the existing full-layout path so
      prior expansions are cleared and the replacement graph is laid out once

## 4. Add automated coverage
- [ ] 4.1 Add API-client and page coverage for inventories above the default
      API limit, page termination, grouping, deterministic label sorting,
      combined type/text filtering, selected-root preservation, loading/error/
      no-match states, preserved option values/text, depth-1 expansion
      requests, and the failure toast
- [ ] 4.2 Add `LineageGraph.test.tsx` coverage for API-node callback mapping,
      successful internal merge, no-op duplicate expansion, and stale-response
      rejection; mock React Flow at the component boundary and verify
      double-click zoom is disabled only when expansion is enabled
- [ ] 4.3 Extend `lineageLayout.test.ts` for node/edge deduplication, existing
      position preservation, translated new-node placement, and collision
      avoidance

## 5. Validate behavior
- [ ] 5.1 Run `pnpm test`, `pnpm type-check`, and `pnpm lint` in
      `tools/print-lineage-ui/`
- [ ] 5.2 Manually verify complete inventory loading, grouped ordering,
      type/text filtering, selected-root preservation, single-click selection,
      successful double-click expansion, preserved dragged positions/viewport,
      failure feedback, no double-click zoom during expansion, and reset
      behavior after root/depth changes
- [ ] 5.3 Run
      `openspec validate update-lineage-graph-ux --strict --no-interactive`

## 6. Deliver
- [ ] 6.1 Commit on the implementation worktree branch and push it
- [ ] 6.2 Open or update a pull request targeting `dev`
