# Change: Tag Input UX — Autocomplete and Colored Pills

## Why

Tags on project creation are a plain `<input>` with space-separated values.
This means users must remember their own tag vocabulary, typos silently create
new tags, and there is no visual distinction between reused tags (consistent
cross-project vocabulary) and brand-new ones (signal that a new concept is
being introduced). The result: projects end up with inconsistent tags and
search recall suffers.

## What Changes

### 1. New backend endpoint: `GET /meta/tags`

Returns a sorted, deduplicated list of every tag currently applied to any node.

```
GET /meta/tags
→ 200 ["fdm", "flexible", "hydro", "petg", "tpu"]
```

- Use a database helper that reads the existing whitespace-delimited
  `nodes.tags` values, ignores empty values, deduplicates exact stored tags,
  and returns deterministic sorted output.
- No auth or filtering needed (all tags are already visible in the UI).

### 2. Tag autocomplete in `Projects.tsx` create form

- Replace the plain tags `<input>` with a tag pill input:
  - User types a prefix → dropdown appears with matching existing tags.
  - Pressing Space, Enter, or Tab (or clicking a suggestion) commits the
    current input as a tag pill.
  - Clicking outside the input (blur) also commits any pending text.
  - Each committed tag renders as a removable pill (× button).
  - Duplicate pills are prevented case-insensitively.
  - New tags preserve typed casing; choosing an existing suggestion uses that
    suggestion's canonical spelling.
- Tag pills are color-coded:
  - **Purple** (`bg-purple-100 border-purple-400 text-purple-700`): tag exists
    in `GET /meta/tags` response (already used elsewhere).
  - **Green** (`bg-green-100 border-green-400 text-green-700`): tag is new
    (not yet in the tags list).
- The underlying form value remains `string[]` — no change to the `createNode`
  call shape.

### 3. Same tag pill input in `ProjectDetail.tsx` edit form

- The Edit form currently does not expose tags at all.
- Add the same tag pill input (with autocomplete + color coding) to the edit
  form so users can update tags on existing projects.
- On save, pass `{ label, meta, tags }` to `updateNode`.

### 4. New API client function

```ts
export const getTags = () => req<string[]>('GET', '/meta/tags')
```

## Impact

- Affected specs: `print-lineage` (Project create/edit UI)
- Affected code:
  - `tools/print-lineage/src/lineage/db.py` — storage-accurate tag catalog
    helper
  - `tools/print-lineage/src/lineage/api.py` — new `/meta/tags` endpoint
  - `tools/print-lineage-ui/src/api/client.ts` — add `getTags`
  - `tools/print-lineage-ui/src/pages/Projects.tsx` — replace tag input
  - `tools/print-lineage-ui/src/pages/ProjectDetail.tsx` — add tag edit
  - `tools/print-lineage-ui/src/components/TagInput.tsx` — new shared component
  - Backend database/API tests, frontend component/page tests, and live API
    smoke tests
  - OpenSpec workflow skills for proposal effort estimation, continual effort
    logging, completion review, and archive summary
- No new npm dependencies — use plain React state + CSS; no external tag-input library.
- Blocked on: none

## Non-Goals

- No tag management UI (rename, merge, delete tags globally).
- No tag colors on `NodeCard` display (pills in NodeCard stay neutral white).
- No tag input on non-Project node types (future scope).
- No fuzzy matching — prefix match only.
