## ADDED Requirements

### Requirement: All-Tags Endpoint
The system SHALL expose `GET /meta/tags` returning a sorted, deduplicated list
of every tag string currently applied to any node in the graph.

#### Scenario: Tags from all node types returned
- **WHEN** nodes of types Project and CADFile exist with tags ["fdm", "petg"]
  and ["fdm", "tpu"] respectively
- **THEN** `GET /meta/tags` returns `["fdm", "petg", "tpu"]` (sorted, deduped)

#### Scenario: Empty graph returns empty list
- **WHEN** no nodes have any tags
- **THEN** `GET /meta/tags` returns `[]`

## MODIFIED Requirements

### Requirement: Project Node — Top-Level Organizer
The system SHALL support a `Project` node type as a human-meaningful organizing
unit (e.g. "Living Room Organizer", "RC Car Body Kit") that sits above the
lineage DAG. A Project SHALL link to one or more `PrinterProject` nodes via
`INCLUDES` edges, to `SourceLink` nodes via `REFERENCES` edges (with an
optional `role` property: inspiration/base/remix), and to `DocFile` nodes via
`DOCUMENTED_BY` edges. Project metadata SHALL include: name, description,
status (planned/in_progress/blocked/paused/complete), tags, thumbnail_path,
and notes. Lineage traversal (ancestor/descendant) SHALL NOT follow `INCLUDES`,
`REFERENCES`, or `DOCUMENTED_BY` edges — these are organizational, not
derivation.

The Projects UI SHALL color each project card by status:
`planned`→gray, `in_progress`→indigo, `blocked`→red, `paused`→yellow,
`complete`→green.

The Project Detail view SHALL allow inline editing of the project name (label)
and SHALL provide a delete action with an inline confirmation prompt. Deleting
a project SHALL call `DELETE /nodes/{id}` and redirect to the projects list.

The Project Detail view SHALL embed a lineage graph rooted at the project node
with depth 5, giving users a visual overview of the full print lineage spawned
by the project.

The Project creation form and Project edit form SHALL use a tag pill input
with autocomplete. Autocomplete suggestions SHALL be sourced from
`GET /meta/tags` and filtered to match the user's current input prefix
(case-insensitive). Committed tags SHALL be rendered as colored pills:
purple when the tag already exists in the system, green when it is new.

#### Scenario: Project card color reflects status
- **WHEN** a Project node has `meta.status = "blocked"`
- **THEN** its card on the Projects list page has a red background and border

#### Scenario: Project card uses default color when status absent
- **WHEN** a Project node has no `status` in `meta`
- **THEN** its card uses the default indigo style

#### Scenario: Project name can be edited from the detail view
- **WHEN** the user opens the Edit form on a Project detail page and changes
  the name to "Tower v2"
- **THEN** `PATCH /nodes/{id}` is called with `{ "label": "Tower v2" }` and
  the page header updates to "Tower v2"

#### Scenario: Project delete with confirm
- **WHEN** the user clicks "Delete project" and confirms the inline prompt
- **THEN** `DELETE /nodes/{id}` is called and the user is redirected to
  `/projects`

#### Scenario: Project delete cancel
- **WHEN** the user clicks "Delete project" but then clicks "Cancel"
- **THEN** no DELETE request is made and the page remains unchanged

#### Scenario: Project detail shows lineage graph
- **WHEN** a Project detail page loads
- **THEN** a lineage graph section appears at the bottom of the page, showing
  any nodes connected to the project via derivation edges (SPAWNED,
  DERIVED_FROM, SLICED_TO, etc.) up to depth 5; the section is hidden if no
  such connections exist (i.e., only the project root would be displayed)
- NOTE: INCLUDES/REFERENCES/DOCUMENTED_BY are organizational edges, not
  derivation edges; PrinterProjects linked via INCLUDES will NOT appear in
  this view

#### Scenario: Autocomplete suggests existing tags on prefix match
- **WHEN** the user types "fd" in the tag input on the create form and "fdm"
  exists in `GET /meta/tags`
- **THEN** a dropdown shows "fdm" as a suggestion

#### Scenario: New tag renders as green pill
- **WHEN** the user commits a tag "mynewtag" that does not appear in
  `GET /meta/tags`
- **THEN** the pill renders with green styling

#### Scenario: Existing tag renders as purple pill
- **WHEN** the user commits a tag "fdm" that already appears in
  `GET /meta/tags`
- **THEN** the pill renders with purple styling

#### Scenario: Tag committed on Space key
- **WHEN** the user types "petg" and presses Space
- **THEN** "petg" is committed as a pill and the text input clears

#### Scenario: Tag committed by alternate actions
- **WHEN** the user has pending non-empty tag text
- **THEN** pressing Enter, pressing Tab, or leaving the input commits the tag

#### Scenario: Existing suggestion selected
- **WHEN** the user clicks a case-insensitive prefix match for an existing tag
- **THEN** the canonical existing spelling is committed and the input clears

#### Scenario: Existing suggestion selected by keyboard
- **WHEN** the user navigates matching suggestions with Arrow keys and presses
  Enter
- **THEN** the active suggestion's canonical spelling is committed

#### Scenario: Duplicate tag is ignored
- **WHEN** a committed tag already matches pending text case-insensitively
- **THEN** committing the pending text does not add another pill

#### Scenario: Tag removed via pill dismiss button
- **WHEN** the user clicks the × on a committed tag pill
- **THEN** that tag is removed from the list

#### Scenario: Tags saved on project creation
- **WHEN** the user commits existing and new tags and submits the Project form
- **THEN** `POST /nodes` receives the exact committed `tags` array

#### Scenario: Existing tags loaded for project edit
- **WHEN** the user opens Edit for a Project that already has tags
- **THEN** those tags are initialized as removable pills

#### Scenario: Tags saved on project update
- **WHEN** the user edits tags on the Project detail page and saves
- **THEN** `PATCH /nodes/{id}` is called with the updated `tags` array

#### Scenario: Updated tags persist
- **WHEN** a Project's tags are updated and the Project is loaded again
- **THEN** the updated tags are displayed and `GET /meta/tags` reflects the
  current tag catalog
