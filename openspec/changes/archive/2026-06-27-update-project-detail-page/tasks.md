## 0. Start
- [x] 0.1 Check out change and mark as in progress

## 1. Editable project name
- [x] 1.1 Add `label` text input to the Edit form in `ProjectDetail.tsx`
       (pre-filled with `project.label`; currently only `meta` is edited)
- [x] 1.2 Update `handleSaveMeta` to pass `{ label, meta }` to `updateNode`

## 2. Delete project
- [x] 2.1 Add "Delete project" button to `ProjectDetail.tsx` with inline
       confirm UI (not a browser confirm dialog — inline Cancel / Confirm)
- [x] 2.2 On confirm, call `deleteNode(id)` then navigate to `/projects`
       (import `useNavigate` from react-router-dom — not yet in `ProjectDetail.tsx`)

## 3. Status-colored project cards
- [x] 3.1 Add optional `statusColor?: string` prop to `NodeCard` component;
       use it to override the type-based color class when provided
- [x] 3.2 In `Projects.tsx`, derive a CSS class from `project.meta.status`
       and pass it as `statusColor` to each `NodeCard`

## 4. Lineage in project detail
- [x] 4.1 Import `LineageGraph` and `getLineage`, and add a "Lineage" section
       to `ProjectDetail.tsx` below existing sections; fetch lineage with
       `getLineage(id, 5)` on mount; pass `subgraph.nodes` as the `allNodes`
       prop (no need to fetch all nodes globally — the graph only shows lineage
       nodes and click resolution only needs those same nodes)
- [x] 4.2 Wire `onNodeClick` on the embedded `LineageGraph` to display a
       `NodeCard` for the selected node below the graph

## 5. Tests
- [x] 5.1 Update or add component tests for the name edit and delete flows
       (new ProjectDetail.test.tsx: 7 tests covering name prefill, save, cancel,
       delete confirm, delete cancel, navigate-on-confirm)
- [x] 5.2 Update or add tests for status color rendering in `NodeCard`
       (NodeCard.test.tsx: 2 new tests for default color and statusColor override)

## 6. Validate
- [x] 6.1 `pnpm test` in `tools/print-lineage-ui/` passes (48 tests)
- [x] 6.2 Manually verify in browser: name edit saves; delete removes project
       and redirects; cards show status colors; lineage graph renders in detail
- [x] 6.3 `openspec validate update-project-detail-page --strict --no-interactive`
