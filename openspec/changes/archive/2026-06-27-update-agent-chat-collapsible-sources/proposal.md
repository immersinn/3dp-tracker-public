# Change: Collapsible Source List in Agent Chat

## Why

The "Sources" list below each AI reply can contain many pill nodes, making
long conversations visually noisy. Users should be able to collapse sources
they've already seen to keep focus on the conversation flow.

## What Changes

- The `SourceList` component in `Search.tsx` gains a toggle button.
- When an agent reply has sources, they are collapsed by default with a
  "Show N sources" button visible.
- Clicking the button expands the list; clicking again collapses it.
- If a reply has no sources, nothing changes (empty list still renders nothing).

## Impact

- Affected specs: `print-lineage` (UI sub-requirement under agent chat)
- Affected code: `tools/print-lineage-ui/src/pages/Search.tsx`
- No backend changes.
- No new dependencies.
- Blocked on: none (but best applied after `add-lineage-agent-chat` merges to dev)
- Relates to: `add-lineage-agent-chat`

## Non-Goals

- No changes to the `/agent/chat` API or response schema.
- No persistence of collapsed/expanded state across page reloads.
- No animation library — plain CSS visibility is sufficient.
