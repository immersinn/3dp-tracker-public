## 0. Start
- [x] 0.1 Check out change and mark as in progress

## 1. Backend: tags endpoint
- [x] 1.1 Add storage-accurate `list_tags(conn)` database helper returning a
      sorted, deduplicated list across all node types
- [x] 1.2 Add `GET /meta/tags` route to `api.py`
- [x] 1.3 Add `getTags` to `tools/print-lineage-ui/src/api/client.ts`

## 2. TagInput component
- [x] 2.1 Create `tools/print-lineage-ui/src/components/TagInput.tsx` with
      controlled `value`, `onChange`, and `existingTags` props
- [x] 2.2 Implement accessible prefix suggestions, Arrow-key navigation, and
      commits via Space/Enter/Tab/blur/suggestion click
- [x] 2.3 Implement case-insensitive duplicate prevention, canonical existing
      suggestion spelling, removal, and purple-existing/green-new pills

## 3. Wire TagInput into Projects create form
- [x] 3.1 Fetch `getTags()` on mount and report load failures through toast
- [x] 3.2 Replace the plain string input with controlled `string[]` TagInput
- [x] 3.3 Submit the exact tags array to `createNode` and reset it on success

## 4. Wire TagInput into ProjectDetail edit form
- [x] 4.1 Fetch the existing tag catalog and add tags to edit state
- [x] 4.2 Initialize existing project tags as pills and reset them on
      cancel/project change/successful save
- [x] 4.3 Save `{ label, meta, tags }` through `updateNode` and reload persisted
      project state

## 5. Component and page tests
- [x] 5.1 Add `TagInput` unit tests for case-insensitive suggestions,
      Arrow-key selection, all five commit paths, duplicate suppression,
      canonical spelling, removal, and existing/new colors
- [x] 5.2 Add Projects page integration test proving `getTags` loading and the
      exact create payload for existing/new tags
- [x] 5.3 Add ProjectDetail page integration tests proving initial tag pills,
      add/remove save payload, and updated tags after reload

## 6. Backend and live API tests
- [x] 6.1 Add database unit tests for sorted/deduplicated extraction and an
      empty catalog
- [x] 6.2 Add FastAPI integration tests for multiple node types, duplicates,
      ordering, empty state, and PATCH-to-catalog behavior
- [x] 6.3 Add a live-uvicorn smoke test that creates tagged nodes, verifies the
      catalog, updates Project tags, and verifies persisted Project/catalog
      state

## 7. OpenSpec skill consistency
- [x] 7.1 Align `openspec-create` effort template fields with continual logging
- [x] 7.2 Correct `openspec-work` repository setup, dependency execution,
      worktree/PR reuse, and continual logging guidance
- [x] 7.3 Correct `openspec-cleanup` archive branch/worktree flow and final
      effort summary
- [x] 7.4 Align `openspec-change-orchestrator` and
      `openspec-review-done-work` with branch and effort evidence rules

## 8. Validate and deliver
- [x] 8.1 Frontend targeted/full tests, type-check, lint, and build pass
- [x] 8.2 Backend targeted/full tests, smoke tests, and Ruff checks pass
- [x] 8.3 Docker Compose UAT confirms healthy API/UI and persisted tag
      create/edit/catalog behavior; component tests confirm autocomplete colors
- [x] 8.4 `openspec validate update-tag-input-ux --strict --no-interactive`
      and all-active-change validation pass
- [x] 8.5 Finalize `effort.md`, commit, push, and update draft PR #17
