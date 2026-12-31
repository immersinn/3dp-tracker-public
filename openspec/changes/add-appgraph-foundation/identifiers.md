# Identifiers and Test-Tag Grammar (proposed, it.3)

Covers D9 (IRI scheme) and the details of D5 (inline test tags). Status:
**Proposed**. Checked against the worked example in `examples/`.

## Design rules

1. **People and agents write short IDs; the graph stores IRIs.** Tags, CLI
   arguments, and JSON output use short IDs. The core expands them to IRIs
   using the base IRI from `appgraph/appgraph.toml`.
2. **IDs come from names that already exist.** OpenSpec headings, file
   paths, and test names. No ID registry to maintain.
3. **An ID does not change when a change is archived.** A requirement added
   in an active change has the same ID as it will have in `openspec/specs/`
   afterwards, so tags written during implementation stay valid.
4. **No automatic numeric suffixes.** Collisions are validation errors, not
   `-2` suffixes, because suffixes change when items are reordered.

## Namespaces

| Prefix | IRI | Owner | Notes |
| --- | --- | --- | --- |
| `ag:` | `https://appgraph.example/ns#` | core | **Placeholder.** Choose a permanent namespace before Phase 1 (open). |
| `app:` | from `appgraph.toml` `base_iri` | repo | e.g. `https://schemas.3dp-tracker.dev/appgraph/` |
| domain | from `appgraph.toml` `[domain]` | repo | e.g. `printing-process#` |

## Slug rule

`slug(text)`: Unicode NFKD → drop non-ASCII → lowercase → replace each run
of characters other than `a-z0-9` with `-` → trim `-` from both ends.

- `Project Node — Top-Level Organizer` → `project-node-top-level-organizer`
- `Evidence is additive to existing sources` →
  `evidence-is-additive-to-existing-sources`

## Short IDs and IRIs

| Kind | Short ID | IRI (under `app:`) |
| --- | --- | --- |
| Capability | `print-lineage` | `cap/print-lineage` |
| Requirement | `print-lineage/semantic-evidence-for-agent-replies` | `req/print-lineage/semantic-evidence-for-agent-replies` |
| Scenario | `print-lineage/semantic-evidence-for-agent-replies#evidence-is-additive-to-existing-sources` | `scn/print-lineage/semantic-evidence-for-agent-replies/evidence-is-additive-to-existing-sources` |
| OpenSpec change | `change:add-ontology-grounded-agent` | `change/add-ontology-grounded-agent` |
| Source file | `code:tools/print-lineage/src/lineage/api.py` | `code/tools/print-lineage/src/lineage/api.py` |
| Code symbol | `code:tools/print-lineage/src/lineage/api.py#ChatResponse` | `code/…/api.py/ChatResponse` (qualified name, `.` for nesting) |
| Test (pytest) | `test:tools/print-lineage/tests/test_agent.py::test_agent_chat_parses_semantic_object_sources_and_evidence` | `test/` + path + `/` + pytest node id after `::` |
| Test (vitest) | `test:tools/print-lineage-ui/src/pages/Search.test.tsx::search-semantic-evidence::collapses-only-the-evidence-associated-with-the-selected-reply` | `describe`/`it` names slugified, joined by `::` |
| Diagram | `diagram:<md-path>#<heading-slug>` | Mermaid block under that heading; if a heading has several blocks, add `-2`, `-3` (derived only, never tagged) |
| Participant | `diagram:…#<heading-slug>/<alias>` | Mermaid participant alias |
| Actor / Goal | `actor:maker`, `goal:<slug>` | authored |

Requirement slugs must be unique within a capability; scenario slugs must be
unique within a requirement. The OpenSpec extractor reports collisions as
errors. (No collisions exist in the current specs.)

## Lifecycle of a requirement ID

| OpenSpec event | What AppGraph records | Effect on tags |
| --- | --- | --- |
| `ADDED` in an active change | Requirement node, `ag:status ag:Proposed`, `ag:introducedBy change:…` | Tags are valid immediately |
| Archived into `specs/` | `ag:status ag:Accepted` | No change |
| `MODIFIED` | `ag:modifiedBy change:…` | No change; scenarios that disappear make their tags errors |
| `RENAMED` (FROM/TO) | New ID; old ID kept as `ag:formerId` | Old-ID tags resolve with a **warning** ("stale tag"); a skill rewrites them |
| `REMOVED` | `ag:status ag:Removed` (kept for history) | Tags become **errors** |
| Heading edited without `RENAMED` | Looks like remove + add | Orphaned tags are errors; the error message suggests the closest new ID |

Open: whether to allow an explicit stable ID under a heading
(`<!-- appgraph-id: … -->`) for requirements that get renamed often.
Deferred until we see how often renames happen.

## Test-tag grammar

```text
tag      := LEADER WS "appgraph:" WS relation WS target ( WS? "," WS? target )* ( WS "--" WS note )?
LEADER   := "#" | "//" | "--" | "*"        ; any line comment, or a line inside a block comment
relation := "verifies" | "exercises"
target   := capability "/" req-slug [ "#" scenario-slug ]
```

Examples:

```python
# appgraph: verifies print-lineage/semantic-evidence-for-agent-replies#evidence-is-additive-to-existing-sources
def test_agent_chat_parses_semantic_object_sources_and_evidence(api_client): ...
```

```ts
// appgraph: verifies print-lineage/semantic-evidence-for-agent-replies#evidence-renders-with-the-correct-chat-reply
it('collapses only the evidence associated with the selected reply', async () => {
```

### Meaning

- **`verifies`**: the test checks the scenario's THEN/AND outcomes. Must
  target a **scenario**. Only `verifies` closes a coverage gap.
- **`exercises`**: the test runs the behavior but does not check the
  scenario's outcome (smoke, integration setup, broader UAT). May target a
  requirement or a scenario. Reported, but does not close gaps.

### Placement

- A tag applies to the **next test definition** after it (`def test_…`,
  `class Test…`, `it(`, `test(`, `describe(`). Only blank lines, other tag
  lines, decorators, or other comments may come in between.
- Several tag lines may stack on one test.
- A tag on a `class` / `describe` applies to every test inside it.
- A tag that is not followed by a test definition is an error.

### Test kind

Unit / integration / UAT is **not** part of the tag. It comes from path
globs in `appgraph.toml` (e.g. `tests/test_*_uat.py` → UAT). This keeps tags
short and lets each repo use its own layout.

## Validation summary

| Condition | Severity |
| --- | --- |
| Tag target does not exist | error |
| Tag target is a former (renamed) ID | warning |
| `verifies` targets a requirement, not a scenario | error |
| Tag not followed by a test definition | error |
| Scenario with no `verifies` | gap (report) |
| Requirement with no scenario | gap (report) |
| Slug collision | error |
