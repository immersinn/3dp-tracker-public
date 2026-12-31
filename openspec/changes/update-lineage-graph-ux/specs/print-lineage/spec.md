## ADDED Requirements

### Requirement: Execution Topology and Audit Prerequisite
The Lineage Graph UX SHALL consume the API's execution topology without
reorienting, synthesizing, or repairing provenance edges. Its implementation
and visual acceptance SHALL use the predecessor's approved
`SlicedFile --EXPORTED_TO--> GCodeFile --PRINTED_AS--> Print` topology, with
`PlannedBoard --TARGETS--> GCodeFile`. The predecessor adds only missing
structurally proven source edges; it does not reorient, remove, or retarget
canonical print and planned-board relationships. Records without one proven
source or with a different existing source remain audit findings.

#### Scenario: Corrected execution topology is preserved during expansion
- **WHEN** a depth-1 response contains canonical SlicedFile, GCodeFile, and
  Print execution edges
- **THEN** expansion merges their API ids, directions, and edge types without
  synthesizing or reversing an `EXPORTED_TO` edge

#### Scenario: Uncorrected audit finding is not inferred
- **WHEN** an API response includes a relationship still retained for
  migration/audit
- **THEN** the graph UX leaves its direction and type unchanged and does not
  attempt correction or create a duplicate canonical edge

### Requirement: Main Lineage Graph Incremental Expansion
The main Lineage page SHALL allow the user to double-click a graph node to
request that node's immediate lineage with
`GET /nodes/{id}/lineage?depth=1`. The returned nodes and edges SHALL be merged
into the current graph by id without moving existing nodes or changing the
current viewport. Newly visible nodes SHALL be positioned from the response's
local topology relative to the clicked node and SHALL NOT overlap an existing
node. The embedded lineage graph on the Project Detail page SHALL remain
non-expandable.

#### Scenario: Double-click adds previously unseen neighbors
- **WHEN** the user double-clicks a node with a neighbor that is not in the
  current main Lineage graph
- **THEN** the page requests depth-1 lineage for the clicked node and adds the
  unseen neighbor and connecting edge without duplicating existing graph items

#### Scenario: Double-click on a fully visible neighborhood is a no-op
- **WHEN** the user double-clicks a node whose returned nodes and edges are
  already present
- **THEN** the graph's nodes, edges, positions, and viewport remain unchanged

#### Scenario: Existing layout and viewport are preserved
- **WHEN** the user drags existing nodes, pans or zooms the canvas, and then
  successfully expands a node
- **THEN** every existing node retains its position, the viewport remains at
  the user's pan and zoom, the double-click does not invoke React Flow's
  built-in zoom, and only unseen nodes receive new positions

#### Scenario: Expansion failure preserves the graph
- **WHEN** the depth-1 lineage request fails
- **THEN** an error toast is shown and no node, edge, position, or viewport
  state changes

#### Scenario: Stale expansion response is ignored
- **WHEN** an expansion request is in flight and the user changes the root or
  depth before that request completes
- **THEN** the replacement subgraph is shown using the normal full layout and
  the earlier expansion response is not merged

#### Scenario: Project Detail graph does not expand
- **WHEN** the user double-clicks a node in the lineage graph embedded on the
  Project Detail page
- **THEN** no depth-1 expansion request is made and the embedded graph is
  unchanged

### Requirement: Lineage Root Selector Grouping and Ordering
The root node selector on the main Lineage page SHALL load every node through
explicit pagination rather than relying on the `GET /nodes` default limit. It
SHALL group options by node type using `<optgroup>` elements. Groups SHALL be
ordered alphabetically by type. Options within a group SHALL be ordered by
label using a case-insensitive comparison, with exact label and node id as
deterministic tie-breakers. The existing placeholder, selected value, option
value, and option text SHALL be preserved.

The selector SHALL provide an "All types" filter with one option per loaded
node type and a text search that trims input and matches node labels by
case-insensitive substring. Type and text filters SHALL combine. Changing a
filter SHALL NOT change the selected root or current graph, and the selected
root SHALL remain available in the selector even when it does not match the
candidate filters. The page SHALL distinguish full-inventory loading, load
failure, and no matching nodes.

#### Scenario: Inventory exceeds the API default page
- **WHEN** more nodes exist than the `GET /nodes` default limit
- **THEN** the root selector requests subsequent pages and includes nodes from
  every page

#### Scenario: Options are grouped by node type
- **WHEN** the selector contains nodes of types CADFile, Print, and GCodeFile
- **THEN** it renders optgroups labelled "CADFile", "GCodeFile", and "Print"
  in that order

#### Scenario: Options are sorted within a group
- **WHEN** the GCodeFile group contains nodes labelled "lid_v2.gcode" and
  "base_plate.gcode"
- **THEN** "base_plate.gcode" appears before "lid_v2.gcode"

#### Scenario: Equal labels have deterministic order
- **WHEN** two nodes in one type group have labels that compare equally without
  case
- **THEN** their exact labels and then ids determine a stable option order

#### Scenario: Grouping preserves selection semantics
- **WHEN** grouping and sorting are applied to the selector
- **THEN** the placeholder remains first, each option value remains its node
  id, each option text remains `[type] label`, and the selected root remains
  selected

#### Scenario: Type and text filters combine
- **WHEN** the user selects type "GCodeFile" and searches for "lid"
- **THEN** candidate options contain only GCodeFile nodes whose labels include
  "lid" without regard to letter case

#### Scenario: Search trims surrounding whitespace
- **WHEN** the user searches for "  plate  "
- **THEN** the selector applies the label substring "plate"

#### Scenario: Filtering preserves the current root
- **WHEN** the selected root does not match a newly applied type or text filter
- **THEN** that root remains selected and available and the current graph is
  not replaced or cleared

#### Scenario: No candidates match
- **WHEN** no unselected node matches the combined filters
- **THEN** the selector communicates that there are no matching nodes without
  clearing the selected root

#### Scenario: Inventory load fails
- **WHEN** any page required for the complete node inventory cannot be loaded
- **THEN** the page reports the failure and does not present a partial first
  page as the complete selector inventory
