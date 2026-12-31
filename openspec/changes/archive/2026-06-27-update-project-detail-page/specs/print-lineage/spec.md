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
  any nodes connected to the project via derivation edges (SPAWNED, DERIVED_FROM,
  SLICED_TO, etc.) up to depth 5; the section is hidden if no such connections
  exist (i.e., only the project root would be displayed)
- NOTE: INCLUDES/REFERENCES/DOCUMENTED_BY are organizational edges, not
  derivation edges; PrinterProjects linked via INCLUDES will NOT appear in this
  view
