## 0. Start
- [x] 0.1 Check out change and mark as in progress

## 1. Implementation
- [x] 1.1 Add collapsed state and toggle button to `SourceList` in
       `tools/print-lineage-ui/src/pages/Search.tsx`
       - Default: collapsed (`open = false`)
       - Button label: "Show N sources" when closed, "Hide sources" when open
       - No change to rendering when `sources.length === 0`

## 2. Tests
- [x] 2.1 Update `Search.test.tsx` — add test that sources are collapsed by
       default and can be expanded with a click

## 3. Validate
- [x] 3.1 `pnpm test` in `tools/print-lineage-ui/` passes (43/43)
- [x] 3.2 Manually verify in browser: sources start collapsed; toggle works
- [x] 3.3 `openspec validate update-agent-chat-collapsible-sources --strict --no-interactive`
