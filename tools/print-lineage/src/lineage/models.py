"""Pydantic models for all node types, edge types, and API schemas."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class NodeType(str, Enum):
    project = "Project"
    build_part = "BuildPart"
    planned_board = "PlannedBoard"
    source_link = "SourceLink"
    cad_file = "CADFile"
    sliced_file = "SlicedFile"
    printer_project = "PrinterProject"
    gcode_file = "GCodeFile"
    doc_file = "DocFile"
    print_ = "Print"
    filament_spool = "FilamentSpool"


class EdgeType(str, Enum):
    includes = "INCLUDES"
    realized_by = "REALIZED_BY"
    requires_board = "REQUIRES_BOARD"
    targets = "TARGETS"
    references = "REFERENCES"
    spawned = "SPAWNED"
    derived_from = "DERIVED_FROM"
    sliced_to = "SLICED_TO"
    part_of = "PART_OF"
    exported_to = "EXPORTED_TO"
    documented_by = "DOCUMENTED_BY"
    printed_as = "PRINTED_AS"
    satisfies_plan = "SATISFIES_PLAN"
    used_spool = "USED_SPOOL"


class ProjectStatus(str, Enum):
    planned = "planned"
    in_progress = "in_progress"
    blocked = "blocked"
    paused = "paused"
    complete = "complete"


# ---------------------------------------------------------------------------
# Type-specific metadata schemas
# ---------------------------------------------------------------------------


class ProjectMeta(BaseModel):
    description: str = ""
    status: ProjectStatus = ProjectStatus.planned
    thumbnail_path: str = ""
    notes: str = ""


class BuildPartMeta(BaseModel):
    description: str = ""
    notes: str = ""


class PlannedBoardMeta(BaseModel):
    notes: str = ""


class SourceLinkMeta(BaseModel):
    url: str = ""
    local_path: str = ""
    title: str = ""
    author: str = ""
    site: str = ""  # Printables/Thingiverse/etc.
    downloaded_at: str = ""


class CADFileMeta(BaseModel):
    format: str = ""  # .FCStd/.step/.f3d/.stl/etc.
    software: str = ""
    version: str = ""
    dimensions_mm: str = ""
    notes: str = ""


class SlicedFileMeta(BaseModel):
    format: str = ""  # .3mf/.chitubox/etc.
    slicer: str = ""
    slicer_version: str = ""
    printer_profile: str = ""
    filament_type: str = ""
    filament_color: str = ""
    layer_height_mm: float | None = None
    infill_pct: int | None = None
    supports: bool = False
    notes: str = ""


class PrinterProjectMeta(BaseModel):
    description: str = ""
    printer: str = ""
    notes: str = ""


class GCodeFileMeta(BaseModel):
    format: str = ".gcode"
    printer: str = ""
    filament_material: str = ""  # intended: PLA/PETG/etc.
    filament_color: str = ""  # intended color from filename
    layer_height_mm: float | None = None
    nozzle_size_mm: float | None = None
    estimated_time_s: int | None = None
    filament_g: float | None = None
    nozzle_temp_c: int | None = None
    bed_temp_c: int | None = None
    notes: str = ""


class DocFileMeta(BaseModel):
    doc_type: str = "guide"  # assembly/guide/datasheet/other
    title: str = ""
    notes: str = ""


class PrintMeta(BaseModel):
    date: str = ""
    printer: str = ""
    actual_time_s: int | None = None
    planned_time_s: int | None = None
    result: str = "success"  # success/fail/partial
    notes: str = ""
    photo_paths: list[str] = Field(default_factory=list)


class FilamentSpoolMeta(BaseModel):
    brand: str = ""
    material: str = ""  # PLA/PETG/ASA/TPU/etc.
    color: str = ""
    color_hex: str = ""
    diameter_mm: float = 1.75
    kg_total: float | None = None
    kg_remaining: float | None = None
    purchase_date: str = ""
    notes: str = ""
    spool_index: int | None = None


NODE_META_SCHEMAS: dict[NodeType, type[BaseModel]] = {
    NodeType.project: ProjectMeta,
    NodeType.build_part: BuildPartMeta,
    NodeType.planned_board: PlannedBoardMeta,
    NodeType.source_link: SourceLinkMeta,
    NodeType.cad_file: CADFileMeta,
    NodeType.sliced_file: SlicedFileMeta,
    NodeType.printer_project: PrinterProjectMeta,
    NodeType.gcode_file: GCodeFileMeta,
    NodeType.doc_file: DocFileMeta,
    NodeType.print_: PrintMeta,
    NodeType.filament_spool: FilamentSpoolMeta,
}


# ---------------------------------------------------------------------------
# Core graph entities
# ---------------------------------------------------------------------------


def _new_id() -> str:
    return str(uuid.uuid4())


class Node(BaseModel):
    id: str = Field(default_factory=_new_id)
    type: NodeType
    label: str
    meta: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    path: str | None = None
    path_hash: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Edge(BaseModel):
    id: str = Field(default_factory=_new_id)
    from_id: str
    to_id: str
    edge_type: EdgeType
    props: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# API request/response schemas
# ---------------------------------------------------------------------------


class NodeCreate(BaseModel):
    type: NodeType
    label: str
    meta: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    path: str | None = None


class NodeUpdate(BaseModel):
    label: str | None = None
    meta: dict[str, Any] | None = None
    tags: list[str] | None = None
    path: str | None = None


class PrintExecutionUpdate(BaseModel):
    """Atomically update a Print's execution GCode and supplied metadata."""

    gcode_file_id: str
    label: str | None = None
    meta: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] | None = None


class PrintExecutionUpdated(BaseModel):
    print: Node
    printed_as_edge: Edge


class EdgeCreate(BaseModel):
    from_id: str
    to_id: str
    edge_type: EdgeType
    props: dict[str, Any] = Field(default_factory=dict)


class PlannedBoardOrderSwap(BaseModel):
    board_id: str
    adjacent_board_id: str


class BuildPartCreate(BaseModel):
    """Request body for atomically creating a BuildPart owned by the
    Project identified in the path."""

    label: str
    meta: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)


class BuildPartCreated(BaseModel):
    part: Node
    realized_by_edge: Edge


class PlannedBoardCreate(BaseModel):
    """Request body for atomically creating a PlannedBoard owned by the
    BuildPart identified in the path and targeting a GCodeFile."""

    target_gcode_file_id: str
    source_sliced_file_id: str | None = None
    sequence: int = Field(gt=0, strict=True)
    label: str
    meta: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)


class PlannedBoardCreated(BaseModel):
    board: Node
    requires_board_edge: Edge
    targets_edge: Edge
    exported_to_edge: Edge


class SubGraph(BaseModel):
    nodes: list[Node]
    edges: list[Edge]


class ScanSuggestion(BaseModel):
    path: str
    detected_type: NodeType
    label: str
    meta: dict[str, Any]


class BuildPlanBoardSummary(BaseModel):
    board_id: str
    board_label: str
    notes: str = ""
    sequence: int
    requires_edge_id: str
    gcode_file_id: str | None = None
    gcode_file_label: str | None = None
    gcode_file_path: str | None = None
    completed: bool = False
    successful_print_id: str | None = None
    successful_print_label: str | None = None


class SlicedFileReference(BaseModel):
    id: str
    label: str
    path: str | None = None


class BuildPlanPartSummary(BaseModel):
    part_id: str
    part_label: str
    description: str = ""
    notes: str = ""
    total_boards: int
    complete_boards: int
    boards: list[BuildPlanBoardSummary]
    sliced_file_references: list[SlicedFileReference] = Field(default_factory=list)


class BuildPlanSummary(BaseModel):
    project_id: str
    project_label: str
    total_parts: int
    complete_parts: int
    total_boards: int
    complete_boards: int
    parts: list[BuildPlanPartSummary]


class PlannedBoardLogContext(BaseModel):
    planned_board_id: str
    planned_board_label: str
    project_id: str | None = None
    project_label: str | None = None
    build_part_id: str | None = None
    build_part_label: str | None = None
    gcode_file_id: str | None = None
    gcode_file_label: str | None = None
    gcode_file_path: str | None = None
