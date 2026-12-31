"""Tests for deterministic mapping-only semantic explanation services."""

from __future__ import annotations

import ast
import inspect

import pytest

import lineage.semantic_explanations as explanations
from lineage.semantic_contract import (
    OBJECT_PROPERTY_MAPPINGS,
    EvidenceKind,
    LedgerStatus,
    SemanticQueryCapability,
)
from lineage.semantic_explanations import (
    RelationshipEndpointError,
    SupportLimitUnavailableError,
    UnknownSemanticTermError,
    describe_concept,
    explain_relationship_path,
    explain_support_limit,
)


def test_describe_planned_board_returns_ontology_and_schema_evidence():
    description = describe_concept("PlannedBoard")

    assert description.label == "Planned board"
    assert description.ontology_iri.endswith("#PlannedBoard")
    assert description.runtime_storage[0].node_type == "PlannedBoard"
    assert description.runtime_storage[0].storage_paths == ("meta.notes",)
    assert [
        (
            relationship.storage_direction,
            relationship.local_term,
            relationship.from_local_term,
            relationship.to_local_term,
            relationship.runtime_storage.edge_type,
        )
        for relationship in description.relationships
    ] == [
        ("incoming", "requiresBoard", "BuildPart", "PlannedBoard", "REQUIRES_BOARD"),
        ("outgoing", "documentedBy", "PlannedBoard", "DocFile", "DOCUMENTED_BY"),
        ("outgoing", "targets", "PlannedBoard", "GCodeFile", "TARGETS"),
    ]
    assert [
        [evidence.kind for evidence in relationship.evidence]
        for relationship in description.relationships
    ] == [
        [EvidenceKind.ontology, EvidenceKind.application_schema],
        [EvidenceKind.ontology, EvidenceKind.application_schema],
        [EvidenceKind.ontology, EvidenceKind.application_schema],
    ]
    assert description.relationships[0].evidence[1].label == (
        "Runtime edge REQUIRES_BOARD: BuildPart to PlannedBoard; "
        "incoming for PlannedBoard."
    )
    assert description.relationships[2].evidence[1].label == (
        "Runtime edge TARGETS: PlannedBoard to GCodeFile; outgoing for PlannedBoard."
    )
    assert [evidence.kind for evidence in description.evidence] == [
        EvidenceKind.ontology,
        EvidenceKind.application_schema,
        EvidenceKind.ontology,
        EvidenceKind.application_schema,
        EvidenceKind.ontology,
        EvidenceKind.application_schema,
        EvidenceKind.ontology,
        EvidenceKind.application_schema,
    ]


def test_describe_object_property_reports_all_runtime_edge_endpoints():
    description = describe_concept("documentedBy")

    assert description.label == "documented by"
    assert description.description == "Attaches a document to a tracked node."
    assert len(description.runtime_storage) == 11
    assert all(storage.kind == "edge" for storage in description.runtime_storage)
    assert {storage.from_node_type for storage in description.runtime_storage} == {
        "Project",
        "BuildPart",
        "PlannedBoard",
        "PrinterProject",
        "SourceLink",
        "CADFile",
        "SlicedFile",
        "GCodeFile",
        "DocFile",
        "Print",
        "FilamentSpool",
    }
    assert {storage.to_node_type for storage in description.runtime_storage} == {
        "DocFile"
    }
    assert description.evidence[1].label == (
        "Runtime edge DOCUMENTED_BY: Project to DocFile."
    )
    assert description.evidence[-1].label == (
        "Runtime edge DOCUMENTED_BY: FilamentSpool to DocFile."
    )


def test_describe_datatype_property_reports_field_storage_evidence():
    description = describe_concept("estimatedDurationSeconds")

    assert description.label == "estimated duration"
    assert description.description == "Estimated execution duration in seconds."
    assert description.runtime_storage[0].kind == "field"
    assert description.runtime_storage[0].storage_paths == (
        "Print.meta.planned_time_s",
        "GCodeFile.meta.estimated_time_s",
    )
    assert description.evidence[1].label == (
        "Runtime storage: Print.meta.planned_time_s, GCodeFile.meta.estimated_time_s."
    )


def test_describe_state_terms_and_vocabulary_reports_normalized_storage():
    success = describe_concept("Success")
    state_relation = describe_concept("hasState")
    vocabulary = describe_concept("State")

    assert success.description == "Normalized runtime value 'success'."
    assert success.runtime_storage[0].model_dump() == {
        "kind": "state",
        "node_type": None,
        "edge_type": None,
        "from_node_type": None,
        "to_node_type": None,
        "storage_paths": ("Print.meta.result",),
        "cardinality": None,
    }
    assert success.evidence[1].label == "Runtime storage: Print.meta.result."

    assert state_relation.description == (
        "Connects supported project or print values to their normalized states."
    )
    assert [
        (storage.node_type, storage.storage_paths)
        for storage in state_relation.runtime_storage
    ] == [
        ("Project", ("meta.status",)),
        ("Print", ("meta.result",)),
    ]
    assert state_relation.evidence[1].label == "Runtime storage: meta.status."
    assert state_relation.evidence[2].label == "Runtime storage: meta.result."

    assert vocabulary.description == (
        "Normalized vocabulary for supported project-status and print-result values."
    )
    assert len(vocabulary.runtime_storage) == 8
    assert {storage.storage_paths for storage in vocabulary.runtime_storage} == {
        ("Project.meta.status",),
        ("Print.meta.result",),
    }


@pytest.mark.parametrize(
    ("local_term", "status", "label", "rationale"),
    [
        (
            "Personnel",
            LedgerStatus.intentionally_future,
            "Personnel",
            "Ontology concept has no first-class runtime node in this release.",
        ),
        (
            "lineageRelation",
            LedgerStatus.unsupported,
            "lineage Relation",
            "Ontology-level abstraction has no direct runtime edge identity.",
        ),
    ],
)
def test_describe_unmapped_ledger_terms_reports_limits_without_storage(
    local_term, status, label, rationale
):
    description = describe_concept(local_term)

    assert description.ledger_status is status
    assert description.label == label
    assert description.runtime_storage == ()
    assert description.description == rationale
    assert len(description.evidence) == 1
    assert description.evidence[0].kind is EvidenceKind.ontology
    assert description.evidence[0].label == (
        f"{description.term_kind.value.replace('_', ' ')}: {label}"
    )


def test_explain_relationship_path_returns_ordered_directed_segments():
    explanation = explain_relationship_path("SlicedFile", "Print")

    assert explanation.found is True
    assert [
        (segment.local_term, segment.from_local_term, segment.to_local_term)
        for segment in explanation.segments
    ] == [
        ("exportedTo", "SlicedFile", "GCodeFile"),
        ("printedAs", "GCodeFile", "Print"),
    ]
    assert all(segment.classification == "lineage" for segment in explanation.segments)
    assert all(segment.traversed_by_lineage for segment in explanation.segments)
    assert [evidence.kind for evidence in explanation.evidence] == [
        EvidenceKind.ontology,
        EvidenceKind.application_schema,
        EvidenceKind.ontology,
        EvidenceKind.application_schema,
    ]


def test_explain_relationship_path_returns_a_deterministic_no_path_result():
    first = explain_relationship_path("DocFile", "Print")
    second = explain_relationship_path("DocFile", "Print")

    assert first == second
    assert first.found is False
    assert first.segments == ()
    assert first.evidence == []
    assert (
        first.message
        == "No directed mapped relationship path exists from DocFile to Print."
    )


def test_explain_relationship_path_excludes_unapproved_mapping_paths():
    explanation = explain_relationship_path("Project", "DocFile")

    assert explanation.found is False
    assert explanation.segments == ()
    assert explanation.evidence == []
    assert (
        explanation.message
        == "No directed mapped relationship path exists from Project to DocFile."
    )


def test_explain_relationship_path_identifies_the_same_mapped_concept():
    explanation = explain_relationship_path("Print", "Print")

    assert explanation.found is True
    assert explanation.segments == ()
    assert explanation.evidence == []
    assert explanation.message == "Print is the same mapped concept as Print."


def test_case_mismatched_or_unknown_terms_are_rejected_deterministically():
    with pytest.raises(
        UnknownSemanticTermError, match="Unknown ontology term: plannedboard\\."
    ):
        describe_concept("plannedboard")
    with pytest.raises(
        UnknownSemanticTermError, match="Unknown ontology term: unknown\\."
    ):
        explain_relationship_path("unknown", "Print")


def test_part_of_meanings_remain_endpoint_qualified_and_authorized():
    printer_project_path = explain_relationship_path("SlicedFile", "PrinterProject")
    print_project_path = explain_relationship_path("Print", "Project")

    printer_project_segment = printer_project_path.segments[0]
    assert (
        printer_project_segment.local_term,
        printer_project_segment.edge_type,
        printer_project_segment.from_local_term,
        printer_project_segment.to_local_term,
    ) == ("printerProjectPartOf", "PART_OF", "SlicedFile", "PrinterProject")
    assert printer_project_segment.classification == "lineage"
    assert printer_project_segment.traversed_by_lineage is True
    print_project_mapping = OBJECT_PROPERTY_MAPPINGS["printPartOfProject"][0]
    assert (
        print_project_mapping.local_term,
        print_project_mapping.identity.edge_type.value,
        print_project_mapping.identity.from_node_type.value,
        print_project_mapping.identity.to_node_type.value,
    ) == ("printPartOfProject", "PART_OF", "Print", "Project")
    assert print_project_mapping.classification.value == "organizational"
    assert print_project_mapping.traversed_by_lineage is True
    assert (
        SemanticQueryCapability.explain_relationship_path
        not in print_project_mapping.approved_handlers
    )
    assert print_project_path.found is False
    assert print_project_path.segments == ()


@pytest.mark.parametrize("local_term", ("Personnel", "Constraint", "lineageRelation"))
def test_explain_support_limit_handles_future_and_unsupported_terms(local_term):
    explanation = explain_support_limit(local_term)

    assert explanation.ledger_status in {
        LedgerStatus.intentionally_future,
        LedgerStatus.unsupported,
    }
    assert explanation.ontology_iri.endswith(f"#{local_term}")
    assert explanation.evidence[0].kind is EvidenceKind.capability_limit
    assert "No corresponding application data is recorded" in explanation.limitation


def test_explain_support_limit_rejects_mapped_terms_and_bad_relationship_endpoints():
    with pytest.raises(
        SupportLimitUnavailableError,
        match="Support-limit explanation is unavailable for mapped term: PlannedBoard\\.",
    ):
        explain_support_limit("PlannedBoard")
    with pytest.raises(
        RelationshipEndpointError,
        match="Relationship paths require a mapped runtime class term: Success\\.",
    ):
        explain_relationship_path("Success", "Print")
    with pytest.raises(
        RelationshipEndpointError,
        match="Relationship paths require a mapped runtime class term: Personnel\\.",
    ):
        explain_relationship_path("Personnel", "Print")


def test_explanations_are_deterministic_and_do_not_import_or_call_database_modules():
    first_description = describe_concept("PlannedBoard")
    second_description = describe_concept("PlannedBoard")
    first_path = explain_relationship_path("SlicedFile", "Print")
    second_path = explain_relationship_path("SlicedFile", "Print")

    assert first_description.model_dump() == second_description.model_dump()
    assert first_path.model_dump() == second_path.model_dump()

    module_tree = ast.parse(inspect.getsource(explanations))
    imported_modules = {
        alias.name
        for node in ast.walk(module_tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    imported_modules.update(
        node.module or ""
        for node in ast.walk(module_tree)
        if isinstance(node, ast.ImportFrom)
    )
    assert not {
        module
        for module in imported_modules
        if module.endswith(("db", "graph", "scanner"))
        or ".db" in module
        or ".graph" in module
    }
    assert not {
        node.func.attr
        for node in ast.walk(module_tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr
        in {"execute", "executemany", "executescript", "fetchone", "fetchall"}
    }
