"""Stable ontology-to-runtime contract for the planned semantic layer.

This module deliberately declares no RDF parser, database query, package-data
configuration, or agent wiring. Those concerns follow this phase's approved
contract in later implementation phases.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from typing import Final, Literal

from pydantic import BaseModel, Field

from .models import EdgeType, NodeType, ProjectStatus

ONTOLOGY_PACKAGE: Final = "lineage"
ONTOLOGY_RESOURCE_OWNER: Final = "lineage.ontology"
CANONICAL_ONTOLOGY_RESOURCE_PATH: Final = "ontology/printing-process.ttl"
ONTOLOGY_IRI: Final = "https://schemas.3dp-tracker.dev/ontology/printing-process"
ONTOLOGY_NAMESPACE: Final = f"{ONTOLOGY_IRI}#"
ONTOLOGY_VERSION: Final = "0.4.0"
RDFLIB_DEPENDENCY_SPECIFIER: Final = "rdflib==7.1.4"


def ontology_term_iri(local_term: str) -> str:
    """Return the canonical IRI for a local printing-process ontology term."""
    return f"{ONTOLOGY_NAMESPACE}{local_term}"


class OntologyTermKind(str, Enum):
    class_ = "class"
    object_property = "object_property"
    datatype_property = "datatype_property"
    state = "state"


class LedgerStatus(str, Enum):
    mapped = "mapped"
    intentionally_future = "intentionally_future"
    unsupported = "unsupported"


class RelationshipClassification(str, Enum):
    lineage = "lineage"
    organizational = "organizational"


class PrintResult(str, Enum):
    success = "success"
    fail = "fail"
    partial = "partial"


class PlanFulfillmentState(str, Enum):
    """Derived fulfillment state for a plan artifact."""

    unstarted = "unstarted"
    attempted = "attempted"
    satisfied = "satisfied"


class SemanticQueryCapability(str, Enum):
    describe_concept = "describe_concept"
    explain_relationship_path = "explain_relationship_path"
    find_successful_prints_by_material = "find_successful_prints_by_material"
    get_board_execution_details = "get_board_execution_details"
    get_project_execution_status = "get_project_execution_status"
    trace_print_provenance = "trace_print_provenance"
    explain_support_limit = "explain_support_limit"


@dataclass(frozen=True)
class QueryCapabilityContract:
    """The fixed interface a later semantic tool implementation must expose."""

    capability: SemanticQueryCapability
    handler_name: str
    accepts: tuple[str, ...]
    data_boundary: str
    evidence: str


@dataclass(frozen=True)
class ClassMapping:
    """Maps a directly stored ontology class to one runtime node type."""

    local_term: str
    node_type: NodeType
    metadata_paths: tuple[str, ...]
    label: str
    description: str

    @property
    def iri(self) -> str:
        return ontology_term_iri(self.local_term)


@dataclass(frozen=True)
class EdgeIdentity:
    """Disambiguates storage edge types that have multiple semantic meanings."""

    edge_type: EdgeType
    from_node_type: NodeType
    to_node_type: NodeType


@dataclass(frozen=True)
class ObjectPropertyMapping:
    """Maps one ontology object-property usage to a concrete storage edge."""

    local_term: str
    identity: EdgeIdentity
    classification: RelationshipClassification
    traversed_by_lineage: bool
    cardinality: str
    label: str
    description: str
    approved_handlers: tuple[SemanticQueryCapability, ...]

    @property
    def iri(self) -> str:
        return ontology_term_iri(self.local_term)


@dataclass(frozen=True)
class DatatypePropertyMapping:
    """Maps an ontology datatype property to its stored value path."""

    local_term: str
    storage_paths: tuple[str, ...]
    label: str
    description: str

    @property
    def iri(self) -> str:
        return ontology_term_iri(self.local_term)


@dataclass(frozen=True)
class StateMapping:
    """Maps one ontology state individual to one supported runtime value."""

    local_term: str
    runtime_value: str
    storage_path: str
    label: str

    @property
    def iri(self) -> str:
        return ontology_term_iri(self.local_term)


@dataclass(frozen=True)
class StatePropertyMapping:
    """Maps the ontology state relation to a node's stored status value."""

    local_term: str
    node_type: NodeType
    storage_path: str
    state_terms: tuple[str, ...]
    label: str

    @property
    def iri(self) -> str:
        return ontology_term_iri(self.local_term)


@dataclass(frozen=True)
class DerivedStateMapping:
    """Maps one ontology state individual to a derived runtime value."""

    local_term: str
    runtime_value: PlanFulfillmentState
    rule_name: str
    label: str

    @property
    def iri(self) -> str:
        return ontology_term_iri(self.local_term)


@dataclass(frozen=True)
class DerivedStatePropertyMapping:
    """Maps a derived state relation to its evaluator and supported states."""

    local_term: str
    node_type: NodeType
    rule_name: str
    state_terms: tuple[str, ...]
    label: str

    @property
    def iri(self) -> str:
        return ontology_term_iri(self.local_term)


@dataclass(frozen=True)
class MetadataValuePredicate:
    """One exact metadata value required by a derived relationship rule."""

    node_type: NodeType
    metadata_path: str
    expected_value: str


@dataclass(frozen=True)
class DerivedRelationshipRule:
    """Typed declaration for a relationship calculated from stored evidence."""

    name: str
    local_term: str
    from_node_type: NodeType
    to_node_type: NodeType
    subproperty_of: str
    inverse_local_term: str
    required_edges: tuple[EdgeIdentity, ...]
    required_metadata: tuple[MetadataValuePredicate, ...]
    description: str

    @property
    def iri(self) -> str:
        return ontology_term_iri(self.local_term)


@dataclass(frozen=True)
class TermLedgerEntry:
    """Records whether every local ontology term has runtime support."""

    local_term: str
    kind: OntologyTermKind
    status: LedgerStatus
    rationale: str

    @property
    def iri(self) -> str:
        return ontology_term_iri(self.local_term)


CLASS_MAPPINGS: Final[Mapping[str, ClassMapping]] = {
    "Project": ClassMapping(
        "Project",
        NodeType.project,
        (
            "meta.description",
            "meta.status",
            "meta.thumbnail_path",
            "meta.notes",
        ),
        "Project",
        "Top-level organizational record for a tracked make effort.",
    ),
    "BuildPart": ClassMapping(
        "BuildPart",
        NodeType.build_part,
        ("meta.description", "meta.notes"),
        "Build part",
        "Intended printable component tracked within a project.",
    ),
    "PlannedBoard": ClassMapping(
        "PlannedBoard",
        NodeType.planned_board,
        ("meta.notes",),
        "Planned board",
        "Ordered print plan record for a build part.",
    ),
    "PrinterProject": ClassMapping(
        "PrinterProject",
        NodeType.printer_project,
        ("meta.description", "meta.printer", "meta.notes"),
        "Printer project",
        "Legacy named grouping of print plates.",
    ),
    "SourceLink": ClassMapping(
        "SourceLink",
        NodeType.source_link,
        (
            "meta.url",
            "meta.local_path",
            "meta.title",
            "meta.author",
            "meta.site",
            "meta.downloaded_at",
        ),
        "Source link",
        "URL or local origin from which a design was obtained.",
    ),
    "CADFile": ClassMapping(
        "CADFile",
        NodeType.cad_file,
        (
            "meta.format",
            "meta.software",
            "meta.version",
            "meta.dimensions_mm",
            "meta.notes",
        ),
        "CAD file",
        "Source design file.",
    ),
    "SlicedFile": ClassMapping(
        "SlicedFile",
        NodeType.sliced_file,
        (
            "meta.format",
            "meta.slicer",
            "meta.slicer_version",
            "meta.printer_profile",
            "meta.filament_type",
            "meta.filament_color",
            "meta.layer_height_mm",
            "meta.infill_pct",
            "meta.supports",
            "meta.notes",
        ),
        "Sliced file",
        "Slicer master or project file.",
    ),
    "GCodeFile": ClassMapping(
        "GCodeFile",
        NodeType.gcode_file,
        (
            "meta.format",
            "meta.printer",
            "meta.filament_material",
            "meta.filament_color",
            "meta.layer_height_mm",
            "meta.nozzle_size_mm",
            "meta.estimated_time_s",
            "meta.filament_g",
            "meta.nozzle_temp_c",
            "meta.bed_temp_c",
            "meta.notes",
        ),
        "G-code file",
        "Printer-ready output exported from a slicer project.",
    ),
    "DocFile": ClassMapping(
        "DocFile",
        NodeType.doc_file,
        ("meta.doc_type", "meta.title", "meta.notes"),
        "Document file",
        "Guide, instruction, datasheet, or related document.",
    ),
    "Print": ClassMapping(
        "Print",
        NodeType.print_,
        (
            "meta.date",
            "meta.printer",
            "meta.actual_time_s",
            "meta.planned_time_s",
            "meta.result",
            "meta.notes",
            "meta.photo_paths",
        ),
        "Print",
        "Actual physical print attempt.",
    ),
    "FilamentSpool": ClassMapping(
        "FilamentSpool",
        NodeType.filament_spool,
        (
            "meta.brand",
            "meta.material",
            "meta.color",
            "meta.color_hex",
            "meta.diameter_mm",
            "meta.kg_total",
            "meta.kg_remaining",
            "meta.purchase_date",
            "meta.notes",
            "meta.spool_index",
        ),
        "Filament spool",
        "Physical spool consumed by a print.",
    ),
}


def _edge(
    local_term: str,
    edge_type: EdgeType,
    from_node_type: NodeType,
    to_node_type: NodeType,
    classification: RelationshipClassification,
    traversed_by_lineage: bool,
    cardinality: str,
    label: str,
    description: str,
    *approved_handlers: SemanticQueryCapability,
) -> ObjectPropertyMapping:
    return ObjectPropertyMapping(
        local_term=local_term,
        identity=EdgeIdentity(edge_type, from_node_type, to_node_type),
        classification=classification,
        traversed_by_lineage=traversed_by_lineage,
        cardinality=cardinality,
        label=label,
        description=description,
        approved_handlers=approved_handlers,
    )


_DOCUMENTED_BY_MAPPINGS = tuple(
    _edge(
        "documentedBy",
        EdgeType.documented_by,
        node_type,
        NodeType.doc_file,
        RelationshipClassification.organizational,
        False,
        "0..n",
        "documented by",
        "Attaches a document to a tracked node.",
        SemanticQueryCapability.describe_concept,
    )
    for node_type in NodeType
)

OBJECT_PROPERTY_MAPPINGS: Final[Mapping[str, tuple[ObjectPropertyMapping, ...]]] = {
    "spawned": (
        _edge(
            "spawned",
            EdgeType.spawned,
            NodeType.source_link,
            NodeType.cad_file,
            RelationshipClassification.lineage,
            True,
            "0..n",
            "spawned",
            "A source link produced a CAD file.",
            SemanticQueryCapability.trace_print_provenance,
        ),
        _edge(
            "spawned",
            EdgeType.spawned,
            NodeType.printer_project,
            NodeType.gcode_file,
            RelationshipClassification.lineage,
            True,
            "0..n",
            "spawned",
            "A legacy printer project produced a G-code file.",
            SemanticQueryCapability.trace_print_provenance,
        ),
    ),
    "derivedFromSource": (
        _edge(
            "derivedFromSource",
            EdgeType.derived_from,
            NodeType.cad_file,
            NodeType.source_link,
            RelationshipClassification.lineage,
            True,
            "0..n",
            "derived from source",
            "A CAD file records its source link.",
            SemanticQueryCapability.trace_print_provenance,
        ),
    ),
    "slicedTo": (
        _edge(
            "slicedTo",
            EdgeType.sliced_to,
            NodeType.cad_file,
            NodeType.sliced_file,
            RelationshipClassification.lineage,
            True,
            "0..n",
            "sliced to",
            "A CAD file was converted to a slicer project.",
            SemanticQueryCapability.explain_relationship_path,
            SemanticQueryCapability.trace_print_provenance,
        ),
    ),
    "printerProjectPartOf": (
        _edge(
            "printerProjectPartOf",
            EdgeType.part_of,
            NodeType.sliced_file,
            NodeType.printer_project,
            RelationshipClassification.lineage,
            True,
            "0..1",
            "part of printer project",
            "A sliced file belongs to a legacy printer-project grouping.",
            SemanticQueryCapability.explain_relationship_path,
            SemanticQueryCapability.trace_print_provenance,
        ),
    ),
    "exportedTo": (
        _edge(
            "exportedTo",
            EdgeType.exported_to,
            NodeType.sliced_file,
            NodeType.gcode_file,
            RelationshipClassification.lineage,
            True,
            "0..n",
            "exported to",
            "A sliced file explicitly exported a G-code file.",
            SemanticQueryCapability.explain_relationship_path,
            SemanticQueryCapability.get_project_execution_status,
            SemanticQueryCapability.trace_print_provenance,
        ),
    ),
    "printedAs": (
        _edge(
            "printedAs",
            EdgeType.printed_as,
            NodeType.gcode_file,
            NodeType.print_,
            RelationshipClassification.lineage,
            True,
            "0..n",
            "printed as",
            "A G-code file has one or more physical print attempts.",
            SemanticQueryCapability.explain_relationship_path,
            SemanticQueryCapability.get_board_execution_details,
            SemanticQueryCapability.get_project_execution_status,
            SemanticQueryCapability.trace_print_provenance,
        ),
    ),
    "usedSpool": (
        _edge(
            "usedSpool",
            EdgeType.used_spool,
            NodeType.print_,
            NodeType.filament_spool,
            RelationshipClassification.lineage,
            True,
            "0..n",
            "used spool",
            "A print consumed one or more filament spools.",
            SemanticQueryCapability.find_successful_prints_by_material,
            SemanticQueryCapability.get_board_execution_details,
            SemanticQueryCapability.trace_print_provenance,
        ),
    ),
    "includes": (
        _edge(
            "includes",
            EdgeType.includes,
            NodeType.project,
            NodeType.printer_project,
            RelationshipClassification.organizational,
            False,
            "0..n",
            "includes",
            "A project groups legacy printer projects.",
            SemanticQueryCapability.describe_concept,
        ),
    ),
    "references": (
        _edge(
            "references",
            EdgeType.references,
            NodeType.project,
            NodeType.source_link,
            RelationshipClassification.organizational,
            False,
            "0..n",
            "references",
            "A project references a design source.",
            SemanticQueryCapability.trace_print_provenance,
        ),
        _edge(
            "references",
            EdgeType.references,
            NodeType.build_part,
            NodeType.sliced_file,
            RelationshipClassification.organizational,
            False,
            "0..n",
            "references",
            "A build part references a sliced-file master.",
            SemanticQueryCapability.get_project_execution_status,
        ),
    ),
    "documentedBy": _DOCUMENTED_BY_MAPPINGS,
    "realizedBy": (
        _edge(
            "realizedBy",
            EdgeType.realized_by,
            NodeType.build_part,
            NodeType.project,
            RelationshipClassification.organizational,
            False,
            "1",
            "realized by",
            "A build part is tracked by an organizational project.",
            SemanticQueryCapability.get_board_execution_details,
            SemanticQueryCapability.get_project_execution_status,
        ),
    ),
    "requiresBoard": (
        _edge(
            "requiresBoard",
            EdgeType.requires_board,
            NodeType.build_part,
            NodeType.planned_board,
            RelationshipClassification.organizational,
            False,
            "0..n",
            "requires board",
            "A build part has an ordered list of required planned boards.",
            SemanticQueryCapability.describe_concept,
            SemanticQueryCapability.get_board_execution_details,
            SemanticQueryCapability.get_project_execution_status,
        ),
    ),
    "targets": (
        _edge(
            "targets",
            EdgeType.targets,
            NodeType.planned_board,
            NodeType.gcode_file,
            RelationshipClassification.organizational,
            False,
            "1",
            "targets",
            "A planned board targets its required G-code file.",
            SemanticQueryCapability.describe_concept,
            SemanticQueryCapability.get_board_execution_details,
            SemanticQueryCapability.get_project_execution_status,
        ),
    ),
    "printPartOfProject": (
        _edge(
            "printPartOfProject",
            EdgeType.part_of,
            NodeType.print_,
            NodeType.project,
            RelationshipClassification.organizational,
            True,
            "0..1",
            "part of project",
            "A print is grouped under the project for which it ran.",
            SemanticQueryCapability.get_project_execution_status,
        ),
    ),
    "satisfiesPlan": (
        _edge(
            "satisfiesPlan",
            EdgeType.satisfies_plan,
            NodeType.print_,
            NodeType.planned_board,
            RelationshipClassification.organizational,
            False,
            "0..1",
            "attempts plan",
            (
                "Associates a concrete print attempt with the planned board "
                "against which it is evaluated; the association alone does "
                "not prove successful fulfillment."
            ),
            SemanticQueryCapability.get_board_execution_details,
            SemanticQueryCapability.get_project_execution_status,
        ),
    ),
}

EDGE_MAPPINGS_BY_IDENTITY: Final[Mapping[EdgeIdentity, ObjectPropertyMapping]] = {
    mapping.identity: mapping
    for mappings in OBJECT_PROPERTY_MAPPINGS.values()
    for mapping in mappings
}

DATATYPE_PROPERTY_MAPPINGS: Final[Mapping[str, DatatypePropertyMapping]] = {
    "sequenceIndex": DatatypePropertyMapping(
        "sequenceIndex",
        ("edge[REQUIRES_BOARD].props.sequence",),
        "sequence index",
        "Order of a planned board within a build part.",
    ),
    "estimatedDurationSeconds": DatatypePropertyMapping(
        "estimatedDurationSeconds",
        ("Print.meta.planned_time_s", "GCodeFile.meta.estimated_time_s"),
        "estimated duration",
        "Estimated execution duration in seconds.",
    ),
    "actualDurationSeconds": DatatypePropertyMapping(
        "actualDurationSeconds",
        ("Print.meta.actual_time_s",),
        "actual duration",
        "Recorded print execution duration in seconds.",
    ),
}

PROJECT_STATUS_NORMALIZATIONS: Final[Mapping[ProjectStatus, str]] = {
    ProjectStatus.planned: ontology_term_iri("Planned"),
    ProjectStatus.in_progress: ontology_term_iri("InProgress"),
    ProjectStatus.blocked: ontology_term_iri("Blocked"),
    ProjectStatus.paused: ontology_term_iri("Paused"),
    ProjectStatus.complete: ontology_term_iri("Completed"),
}

PRINT_RESULT_NORMALIZATIONS: Final[Mapping[PrintResult, str]] = {
    PrintResult.success: ontology_term_iri("Success"),
    PrintResult.fail: ontology_term_iri("Failed"),
    PrintResult.partial: ontology_term_iri("Partial"),
}

PLAN_FULFILLMENT_STATE_NORMALIZATIONS: Final[Mapping[PlanFulfillmentState, str]] = {
    PlanFulfillmentState.unstarted: ontology_term_iri("Unstarted"),
    PlanFulfillmentState.attempted: ontology_term_iri("Attempted"),
    PlanFulfillmentState.satisfied: ontology_term_iri("Satisfied"),
}

STATE_MAPPINGS: Final[Mapping[str, StateMapping]] = {
    "Planned": StateMapping("Planned", "planned", "Project.meta.status", "Planned"),
    "InProgress": StateMapping(
        "InProgress", "in_progress", "Project.meta.status", "In progress"
    ),
    "Blocked": StateMapping("Blocked", "blocked", "Project.meta.status", "Blocked"),
    "Paused": StateMapping("Paused", "paused", "Project.meta.status", "Paused"),
    "Completed": StateMapping(
        "Completed", "complete", "Project.meta.status", "Completed"
    ),
    "Failed": StateMapping("Failed", "fail", "Print.meta.result", "Failed"),
    "Partial": StateMapping("Partial", "partial", "Print.meta.result", "Partial"),
    "Success": StateMapping("Success", "success", "Print.meta.result", "Success"),
}

DERIVED_STATE_MAPPINGS: Final[Mapping[str, DerivedStateMapping]] = {
    "Unstarted": DerivedStateMapping(
        "Unstarted",
        PlanFulfillmentState.unstarted,
        "planned_board_fulfillment",
        "Unstarted",
    ),
    "Attempted": DerivedStateMapping(
        "Attempted",
        PlanFulfillmentState.attempted,
        "planned_board_fulfillment",
        "Attempted",
    ),
    "Satisfied": DerivedStateMapping(
        "Satisfied",
        PlanFulfillmentState.satisfied,
        "planned_board_fulfillment",
        "Satisfied",
    ),
}

STATE_PROPERTY_MAPPINGS: Final[Mapping[str, tuple[StatePropertyMapping, ...]]] = {
    "hasState": (
        StatePropertyMapping(
            "hasState",
            NodeType.project,
            "meta.status",
            ("Planned", "InProgress", "Blocked", "Paused", "Completed"),
            "has state",
        ),
        StatePropertyMapping(
            "hasState",
            NodeType.print_,
            "meta.result",
            ("Success", "Failed", "Partial"),
            "has state",
        ),
    ),
}

DERIVED_STATE_PROPERTY_MAPPINGS: Final[
    Mapping[str, tuple[DerivedStatePropertyMapping, ...]]
] = {
    "hasFulfillmentState": (
        DerivedStatePropertyMapping(
            "hasFulfillmentState",
            NodeType.planned_board,
            "planned_board_fulfillment",
            ("Unstarted", "Attempted", "Satisfied"),
            "has fulfillment state",
        ),
    ),
}

DERIVED_RELATIONSHIP_RULES: Final[Mapping[str, DerivedRelationshipRule]] = {
    "planned_board_fulfillment": DerivedRelationshipRule(
        name="planned_board_fulfillment",
        local_term="completesPlan",
        from_node_type=NodeType.print_,
        to_node_type=NodeType.planned_board,
        subproperty_of="satisfiesPlan",
        inverse_local_term="completedBy",
        required_edges=(
            EdgeIdentity(
                EdgeType.satisfies_plan,
                NodeType.print_,
                NodeType.planned_board,
            ),
            EdgeIdentity(
                EdgeType.targets,
                NodeType.planned_board,
                NodeType.gcode_file,
            ),
            EdgeIdentity(
                EdgeType.printed_as,
                NodeType.gcode_file,
                NodeType.print_,
            ),
        ),
        required_metadata=(
            MetadataValuePredicate(
                NodeType.print_,
                "meta.result",
                PrintResult.success.value,
            ),
        ),
        description=(
            "A Print completes a PlannedBoard only when it is associated through "
            "SATISFIES_PLAN, has result success, and is PRINTED_AS from the exact "
            "GCodeFile targeted by that board."
        ),
    ),
}

QUERY_CAPABILITY_CONTRACTS: Final[
    Mapping[SemanticQueryCapability, QueryCapabilityContract]
] = {
    SemanticQueryCapability.describe_concept: QueryCapabilityContract(
        SemanticQueryCapability.describe_concept,
        "describe_concept",
        ("local_term",),
        "Semantic mapping only; no instance query.",
        "Ontology and application-schema evidence.",
    ),
    SemanticQueryCapability.explain_relationship_path: QueryCapabilityContract(
        SemanticQueryCapability.explain_relationship_path,
        "explain_relationship_path",
        ("from_local_term", "to_local_term"),
        "Semantic mapping only; no instance query.",
        "Ontology property and traversal evidence.",
    ),
    SemanticQueryCapability.find_successful_prints_by_material: QueryCapabilityContract(
        SemanticQueryCapability.find_successful_prints_by_material,
        "find_successful_prints_by_material",
        ("material", "brand"),
        "Fixed parameterized SQLite helper only.",
        "Print/spool source nodes and used-spool edge evidence.",
    ),
    SemanticQueryCapability.get_board_execution_details: QueryCapabilityContract(
        SemanticQueryCapability.get_board_execution_details,
        "get_board_execution_details",
        ("board_ids", "exact_label", "project_id"),
        "Fixed parameterized SQLite and graph helper only.",
        "Board, owner, target, execution, satisfaction, and spool evidence.",
    ),
    SemanticQueryCapability.get_project_execution_status: QueryCapabilityContract(
        SemanticQueryCapability.get_project_execution_status,
        "get_project_execution_status",
        ("project_id", "board_filter", "part_label", "limit"),
        "Fixed parameterized SQLite and graph helper only.",
        "Project, plan, target, execution, and satisfaction evidence.",
    ),
    SemanticQueryCapability.trace_print_provenance: QueryCapabilityContract(
        SemanticQueryCapability.trace_print_provenance,
        "trace_print_provenance",
        ("print_id",),
        "Fixed read-only graph helper only.",
        "Concrete source-to-material node and edge evidence.",
    ),
    SemanticQueryCapability.explain_support_limit: QueryCapabilityContract(
        SemanticQueryCapability.explain_support_limit,
        "explain_support_limit",
        ("local_term",),
        "Term ledger only; no instance query.",
        "Ontology IRI and capability-limit evidence.",
    ),
}


def _ledger_entries(
    kind: OntologyTermKind,
    status: LedgerStatus,
    rationale: str,
    *terms: str,
) -> dict[str, TermLedgerEntry]:
    return {term: TermLedgerEntry(term, kind, status, rationale) for term in terms}


LOCAL_TERM_LEDGER: Final[Mapping[str, TermLedgerEntry]] = {
    **_ledger_entries(
        OntologyTermKind.class_,
        LedgerStatus.mapped,
        "Directly represented by a runtime node or mapped state vocabulary.",
        *CLASS_MAPPINGS.keys(),
        "State",
        "PlanFulfillmentState",
    ),
    **_ledger_entries(
        OntologyTermKind.class_,
        LedgerStatus.intentionally_future,
        "Ontology concept has no first-class runtime node in this release.",
        "MakeProject",
        "MakeTarget",
        "Product",
        "PlanArtifact",
        "ExecutionStep",
        "SourceStep",
        "SliceStep",
        "ExportStep",
        "PrintStep",
        "AssembleStep",
        "Resource",
        "Machine",
        "Personnel",
        "Artifact",
        "DigitalArtifact",
        "PhysicalArtifact",
        "Material",
        "Component",
        "PrintedPart",
        "Fastener",
        "Adhesive",
        "InstructionArtifact",
        "Constraint",
    ),
    **_ledger_entries(
        OntologyTermKind.object_property,
        LedgerStatus.mapped,
        "Mapped to an endpoint-qualified storage edge or supported state field.",
        *OBJECT_PROPERTY_MAPPINGS.keys(),
        "hasState",
        *DERIVED_STATE_PROPERTY_MAPPINGS.keys(),
        *(rule.local_term for rule in DERIVED_RELATIONSHIP_RULES.values()),
        *(rule.inverse_local_term for rule in DERIVED_RELATIONSHIP_RULES.values()),
    ),
    **_ledger_entries(
        OntologyTermKind.object_property,
        LedgerStatus.intentionally_future,
        "Requires a future first-class plan, resource, assembly, or constraint model.",
        "decomposesInto",
        "dependsOn",
        "assignedTo",
        "hasInput",
        "hasOutput",
        "hasComponent",
        "guidedBy",
        "hasConstraint",
        "specifiesOutput",
    ),
    **_ledger_entries(
        OntologyTermKind.object_property,
        LedgerStatus.unsupported,
        "Ontology-level abstraction has no direct runtime edge identity.",
        "lineageRelation",
        "organizationalRelation",
        "plannedFor",
        "hasPlanStep",
    ),
    **_ledger_entries(
        OntologyTermKind.datatype_property,
        LedgerStatus.mapped,
        "Mapped to a concrete metadata or edge-property path.",
        *DATATYPE_PROPERTY_MAPPINGS.keys(),
    ),
    **_ledger_entries(
        OntologyTermKind.datatype_property,
        LedgerStatus.intentionally_future,
        "Requires a future constraint representation.",
        "constraintExpression",
    ),
    **_ledger_entries(
        OntologyTermKind.state,
        LedgerStatus.mapped,
        "Normalized from a supported ProjectStatus or Print result value.",
        *STATE_MAPPINGS.keys(),
        *DERIVED_STATE_MAPPINGS.keys(),
    ),
    **_ledger_entries(
        OntologyTermKind.state,
        LedgerStatus.intentionally_future,
        "Generic process state is not an alias for a current ProjectStatus.",
        "Pending",
    ),
}


class EvidenceKind(str, Enum):
    ontology = "ontology"
    application_schema = "application_schema"
    instance_node = "instance_node"
    instance_edge = "instance_edge"
    capability_limit = "capability_limit"


class ChatSource(BaseModel):
    """Existing node-source shape, shared with the session handoff envelope."""

    id: str
    type: str
    label: str


class SemanticEvidence(BaseModel):
    """Typed ontology, schema, or concrete-edge evidence for one chat reply."""

    kind: EvidenceKind
    label: str
    ontology_iri: str
    node_id: str | None = None
    edge_id: str | None = None
    from_node_id: str | None = None
    to_node_id: str | None = None
    edge_type: EdgeType | None = None


class SessionEvidenceEnvelope(BaseModel):
    """Versioned reply evidence handed to the later session-memory change."""

    schema_version: Literal["1.0"] = "1.0"
    sources: list[ChatSource] = Field(default_factory=list)
    evidence: list[SemanticEvidence] = Field(default_factory=list)
