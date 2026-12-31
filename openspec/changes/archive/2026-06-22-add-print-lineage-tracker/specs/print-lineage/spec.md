## ADDED Requirements

### Requirement: Project Node — Top-Level Organizer
The system SHALL support a `Project` node type as a human-meaningful organizing
unit (e.g. "Living Room Organizer", "RC Car Body Kit") that sits above the
lineage DAG. A Project SHALL link to one or more `PrinterProject` nodes via
`INCLUDES` edges, to `SourceLink` nodes via `REFERENCES` edges (with an
optional `role` property: inspiration/base/remix), and to `DocFile` nodes via
`DOCUMENTED_BY` edges. Project metadata SHALL include: name, description,
status (designing/printing/complete/paused), tags, thumbnail_path, and notes.
Lineage traversal (ancestor/descendant) SHALL NOT follow `INCLUDES`,
`REFERENCES`, or `DOCUMENTED_BY` edges — these are organizational, not
derivation.

#### Scenario: Project spans multiple PrinterProjects
- **WHEN** a Project is created and linked via INCLUDES to two PrinterProjects
  (e.g. "base plate" and "lid")
- **THEN** `GET /projects/{id}` returns both PrinterProjects under the project

#### Scenario: Project references multiple sources
- **WHEN** a Project has REFERENCES edges to two SourceLinks with roles
  "base" and "remix"
- **THEN** the project detail response includes both SourceLinks with their roles

#### Scenario: Lineage traversal stops at Project boundary
- **WHEN** lineage is queried for a Print node
- **THEN** the subgraph does NOT include Project nodes (traversal follows only
  derivation edges: SPAWNED, DERIVED_FROM, SLICED_TO, PART_OF, EXPORTED_TO,
  PRINTED_AS)

### Requirement: Graph Data Model
The system SHALL represent print artifacts as a directed graph where nodes are
typed artifacts (Project, SourceLink, CADFile, SlicedFile, PrinterProject,
GCodeFile, DocFile, Print, FilamentSpool) and edges are typed
derivation/membership/organizational relationships (INCLUDES, REFERENCES,
SPAWNED, DERIVED_FROM, SLICED_TO, PART_OF, EXPORTED_TO, DOCUMENTED_BY,
PRINTED_AS, USED_SPOOL). Each node type SHALL carry a type-specific metadata
schema stored as a JSON blob alongside common fields (id, label, tags, path,
timestamps). A SlicedFile MAY have multiple SLICED_TO edges from different
CADFile nodes (mixed-source plates).

#### Scenario: Node with full metadata
- **WHEN** a GCodeFile node is created with path, printer, estimated_time_s,
  filament_g, nozzle_temp_c, bed_temp_c
- **THEN** all fields are persisted and retrievable by node id

#### Scenario: Edge records derivation
- **WHEN** a SLICED_TO edge is created from a CADFile node to a SlicedFile node
- **THEN** querying the CADFile's descendants returns the SlicedFile

### Requirement: SQLite Persistence
The system SHALL persist all nodes and edges in a local SQLite database with an
FTS5 virtual table over node labels and tags. The schema SHALL use a JSON blob
for type-specific metadata so new fields can be added without migrations.

#### Scenario: Deduplication by path hash
- **WHEN** a scanner attempts to add a file already present (same sha256 path
  hash)
- **THEN** the existing node is updated rather than duplicated

#### Scenario: Full-text search
- **WHEN** a user searches for "benchy"
- **THEN** all nodes whose label or tags contain "benchy" are returned

### Requirement: In-Memory Graph Traversal
The system SHALL load the full node/edge graph into a networkx DiGraph on
startup and keep it in sync with writes. Lineage queries SHALL use networkx
traversal with a configurable depth limit.

#### Scenario: Ancestor traversal
- **WHEN** lineage is queried for a Print node with depth=10
- **THEN** the response subgraph includes the originating GCodeFile,
  SlicedFile, CADFile, and SourceLink

#### Scenario: Depth limit respected
- **WHEN** lineage is queried with depth=1
- **THEN** only directly connected nodes (±1 hop) are returned

### Requirement: File System Scanner
The system SHALL scan a directory tree and classify files by extension into
node types. The scanner SHALL parse gcode headers for print settings and 3mf
ZIP metadata for slicer settings. Scanner results SHALL be returned as
suggestions requiring user confirmation before being committed to the graph.

#### Scenario: Gcode header extraction
- **WHEN** a .gcode file with `; nozzle_temperature: 215` in its header is scanned
- **THEN** the suggested GCodeFile node has nozzle_temp_c=215

#### Scenario: Unknown extension skipped
- **WHEN** a .zip file is encountered during scan
- **THEN** it is not included in scan suggestions

### Requirement: FastAPI Backend
The system SHALL expose a FastAPI HTTP API for node/edge CRUD, lineage
traversal, full-text search, file scan, and project summary. The API SHALL
return typed JSON responses matching Pydantic models.

#### Scenario: Lineage endpoint returns subgraph
- **WHEN** GET /nodes/{id}/lineage?depth=3 is called
- **THEN** the response contains a `nodes` array and an `edges` array
  representing the subgraph within 3 hops

#### Scenario: Scan endpoint accepts directory path
- **WHEN** POST /scan is called with {"root": "/home/user/prints"}
- **THEN** the response contains a list of suggested nodes with detected type
  and extracted metadata

### Requirement: React Frontend
The system SHALL provide a React/TypeScript single-page application for
creating and viewing PrinterProjects, navigating lineage graphs, searching
files, and logging actual prints. The lineage graph SHALL be rendered with
react-flow, with nodes colored by type.

#### Scenario: Project creation
- **WHEN** a user fills the new-project form and submits
- **THEN** a PrinterProject node is created and appears in the projects list

#### Scenario: Lineage navigation
- **WHEN** a user clicks a node in the lineage graph
- **THEN** a detail panel shows that node's metadata and connected edges

#### Scenario: File search and navigation
- **WHEN** a user searches for a term and selects a result
- **THEN** the file's path is displayed and copyable for navigation

### Requirement: FilamentSpool Node and Spool Tracking
The system SHALL support a `FilamentSpool` node type for tracking physical
filament spools. A FilamentSpool node SHALL carry: brand, material (PLA/PETG/
ASA/TPU/etc.), color, color_hex (optional), diameter_mm, kg_total, kg_remaining,
purchase_date, and notes. A `GCodeFile` node SHALL carry a `filament_spec` field
(intended material + color, parseable from gcode filename conventions). A Print
SHALL link to the actual spool used via a `USED_SPOOL` edge, enabling per-spool
consumption tracking and cost-per-print analysis.

#### Scenario: Spool consumption tracking
- **WHEN** a Print node with USED_SPOOL edge to a FilamentSpool is created
- **THEN** querying the FilamentSpool's incoming USED_SPOOL edges returns all
  prints that consumed that spool

#### Scenario: GCodeFile carries intended filament spec
- **WHEN** a GCodeFile is created with filament_material="PETG" and
  filament_color="gray"
- **THEN** the node's meta fields reflect the intended filament spec,
  distinct from the actual spool used at print time

### Requirement: CLI Interface
The system SHALL provide a Typer CLI for scanning directories, adding
nodes/edges, searching, and printing lineage trees without the frontend.

#### Scenario: CLI scan
- **WHEN** `lineage scan /path/to/prints` is run
- **THEN** scan suggestions are printed in tabular form and the user is
  prompted to confirm each batch

#### Scenario: CLI lineage tree
- **WHEN** `lineage lineage <node-id>` is run
- **THEN** an ASCII tree of ancestors and descendants is printed to stdout
