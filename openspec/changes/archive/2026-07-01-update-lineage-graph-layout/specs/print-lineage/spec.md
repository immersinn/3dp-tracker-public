## ADDED Requirements

### Requirement: Lineage Graph Topology-Aware Layout
The lineage graph SHALL use a topology-aware directed layout algorithm (dagre,
TB direction) to position nodes. Node positions SHALL reflect graph depth so
that derivation ancestors appear above their descendants. All edges SHALL
render with a closed arrowhead at the target end. Edge anchors SHALL attach to
the bottom of source nodes and the top of target nodes, matching the top-to-bottom
flow direction.

#### Scenario: Parent renders above child
- **WHEN** a lineage subgraph contains a `CADFile → GCodeFile → Print` chain
- **THEN** `CADFile` is positioned above `GCodeFile`, which is above `Print`,
  with edges pointing downward through the chain

#### Scenario: Edge anchors correct for TB layout
- **WHEN** the lineage graph renders a directed edge from node A to node B
- **THEN** the edge leaves from the bottom handle of node A and arrives at the
  top handle of node B, regardless of array order in the API response

#### Scenario: Closed arrowhead on all edges
- **WHEN** any lineage edge is rendered
- **THEN** a closed arrowhead is visible at the target end of the edge,
  indicating the direction of derivation

#### Scenario: fitView still active after layout
- **WHEN** the lineage graph finishes laying out nodes
- **THEN** the viewport auto-fits to show all nodes without requiring manual
  zoom or pan
