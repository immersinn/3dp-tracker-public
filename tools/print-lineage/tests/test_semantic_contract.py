"""Tests for the phase-one ontology semantic contract declarations."""

from lineage.api import ChatResponse
from lineage.models import EdgeType, NodeType, ProjectStatus
from lineage.semantic_contract import (
    CANONICAL_ONTOLOGY_RESOURCE_PATH,
    DERIVED_RELATIONSHIP_RULES,
    DERIVED_STATE_MAPPINGS,
    DERIVED_STATE_PROPERTY_MAPPINGS,
    EDGE_MAPPINGS_BY_IDENTITY,
    LOCAL_TERM_LEDGER,
    OBJECT_PROPERTY_MAPPINGS,
    ONTOLOGY_IRI,
    ONTOLOGY_VERSION,
    PLAN_FULFILLMENT_STATE_NORMALIZATIONS,
    PRINT_RESULT_NORMALIZATIONS,
    PROJECT_STATUS_NORMALIZATIONS,
    QUERY_CAPABILITY_CONTRACTS,
    RDFLIB_DEPENDENCY_SPECIFIER,
    STATE_MAPPINGS,
    STATE_PROPERTY_MAPPINGS,
    ChatSource,
    EdgeIdentity,
    EvidenceKind,
    LedgerStatus,
    PlanFulfillmentState,
    PrintResult,
    SemanticEvidence,
    SemanticQueryCapability,
    SessionEvidenceEnvelope,
    ontology_term_iri,
)


def test_canonical_ontology_contract_is_mapping_owned():
    assert CANONICAL_ONTOLOGY_RESOURCE_PATH == "ontology/printing-process.ttl"
    assert ONTOLOGY_IRI == ("https://schemas.3dp-tracker.dev/ontology/printing-process")
    assert ONTOLOGY_VERSION == "0.4.0"
    assert RDFLIB_DEPENDENCY_SPECIFIER == "rdflib==7.1.4"


def test_local_term_ledger_accounts_for_every_ontology_term():
    expected_terms = {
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
        "State",
        "PlanFulfillmentState",
        "Constraint",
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
        "lineageRelation",
        "organizationalRelation",
        "plannedFor",
        "hasPlanStep",
        "decomposesInto",
        "dependsOn",
        "assignedTo",
        "hasInput",
        "hasOutput",
        "hasComponent",
        "guidedBy",
        "hasState",
        "hasFulfillmentState",
        "hasConstraint",
        "spawned",
        "derivedFromSource",
        "slicedTo",
        "printerProjectPartOf",
        "exportedTo",
        "printedAs",
        "usedSpool",
        "includes",
        "references",
        "documentedBy",
        "realizedBy",
        "requiresBoard",
        "specifiesOutput",
        "targets",
        "printPartOfProject",
        "satisfiesPlan",
        "completesPlan",
        "completedBy",
        "sequenceIndex",
        "estimatedDurationSeconds",
        "actualDurationSeconds",
        "constraintExpression",
        "Pending",
        "Planned",
        "InProgress",
        "Blocked",
        "Paused",
        "Completed",
        "Failed",
        "Partial",
        "Success",
        "Unstarted",
        "Attempted",
        "Satisfied",
    }
    assert set(LOCAL_TERM_LEDGER) == expected_terms
    assert {entry.status for entry in LOCAL_TERM_LEDGER.values()} == set(LedgerStatus)
    assert LOCAL_TERM_LEDGER["Pending"].status is LedgerStatus.intentionally_future
    assert LOCAL_TERM_LEDGER["Planned"].status is LedgerStatus.mapped
    assert LOCAL_TERM_LEDGER["PlanFulfillmentState"].status is LedgerStatus.mapped
    assert LOCAL_TERM_LEDGER["completesPlan"].status is LedgerStatus.mapped


def test_part_of_meanings_are_endpoint_qualified_and_preserve_traversal():
    part_of_mappings = (
        OBJECT_PROPERTY_MAPPINGS["printerProjectPartOf"]
        + OBJECT_PROPERTY_MAPPINGS["printPartOfProject"]
    )
    assert {mapping.identity for mapping in part_of_mappings} == {
        EdgeIdentity(EdgeType.part_of, NodeType.sliced_file, NodeType.printer_project),
        EdgeIdentity(EdgeType.part_of, NodeType.print_, NodeType.project),
    }
    assert len(EDGE_MAPPINGS_BY_IDENTITY) == sum(
        len(mappings) for mappings in OBJECT_PROPERTY_MAPPINGS.values()
    )
    assert all(mapping.traversed_by_lineage for mapping in part_of_mappings)
    assert all(
        mapping.classification.value == "organizational"
        for mapping in OBJECT_PROPERTY_MAPPINGS["printPartOfProject"]
    )


def test_status_and_print_result_values_are_exhaustively_normalized():
    assert set(PROJECT_STATUS_NORMALIZATIONS) == set(ProjectStatus)
    assert set(PRINT_RESULT_NORMALIZATIONS) == set(PrintResult)
    assert PROJECT_STATUS_NORMALIZATIONS[ProjectStatus.planned].endswith("#Planned")
    assert PROJECT_STATUS_NORMALIZATIONS[ProjectStatus.complete].endswith("#Completed")
    assert PRINT_RESULT_NORMALIZATIONS[PrintResult.success].endswith("#Success")
    assert PRINT_RESULT_NORMALIZATIONS[PrintResult.fail].endswith("#Failed")
    assert PRINT_RESULT_NORMALIZATIONS[PrintResult.partial].endswith("#Partial")
    assert {
        (mapping.node_type, mapping.storage_path)
        for mapping in STATE_PROPERTY_MAPPINGS["hasState"]
    } == {
        (NodeType.project, "meta.status"),
        (NodeType.print_, "meta.result"),
    }


def test_plan_fulfillment_contract_is_typed_and_target_sensitive():
    assert {state.value for state in PlanFulfillmentState} == {
        "unstarted",
        "attempted",
        "satisfied",
    }
    assert set(PLAN_FULFILLMENT_STATE_NORMALIZATIONS) == set(PlanFulfillmentState)
    assert {
        mapping.runtime_value for mapping in DERIVED_STATE_MAPPINGS.values()
    } == set(PlanFulfillmentState)
    assert DERIVED_STATE_PROPERTY_MAPPINGS["hasFulfillmentState"][0].state_terms == (
        "Unstarted",
        "Attempted",
        "Satisfied",
    )

    rule = DERIVED_RELATIONSHIP_RULES["planned_board_fulfillment"]
    assert rule.local_term == "completesPlan"
    assert rule.subproperty_of == "satisfiesPlan"
    assert rule.inverse_local_term == "completedBy"
    assert set(rule.required_edges) == {
        EdgeIdentity(
            EdgeType.satisfies_plan,
            NodeType.print_,
            NodeType.planned_board,
        ),
        EdgeIdentity(EdgeType.targets, NodeType.planned_board, NodeType.gcode_file),
        EdgeIdentity(EdgeType.printed_as, NodeType.gcode_file, NodeType.print_),
    }
    assert rule.required_metadata[0].metadata_path == "meta.result"
    assert rule.required_metadata[0].expected_value == PrintResult.success.value


def test_board_execution_detail_query_contract_matches_public_tool_boundary():
    capability = SemanticQueryCapability.get_board_execution_details
    contract = QUERY_CAPABILITY_CONTRACTS[capability]

    assert contract.capability is capability
    assert contract.handler_name == "get_board_execution_details"
    assert contract.accepts == ("board_ids", "exact_label", "project_id")


def test_project_execution_status_query_contract_matches_public_tool_boundary():
    capability = SemanticQueryCapability.get_project_execution_status
    contract = QUERY_CAPABILITY_CONTRACTS[capability]

    assert contract.capability is capability
    assert contract.handler_name == "get_project_execution_status"
    assert contract.accepts == (
        "project_id",
        "board_filter",
        "part_label",
        "limit",
    )


def test_board_execution_detail_query_has_required_mapping_coverage():
    capability = SemanticQueryCapability.get_board_execution_details
    assert {
        local_term
        for local_term, mappings in OBJECT_PROPERTY_MAPPINGS.items()
        if any(capability in mapping.approved_handlers for mapping in mappings)
    } == {
        "printedAs",
        "usedSpool",
        "realizedBy",
        "requiresBoard",
        "targets",
        "satisfiesPlan",
    }


def test_contract_iri_helpers_are_canonical_for_declared_runtime_terms():
    assert ontology_term_iri("usedSpool") == f"{ONTOLOGY_IRI}#usedSpool"
    assert OBJECT_PROPERTY_MAPPINGS["usedSpool"][0].iri == ontology_term_iri(
        "usedSpool"
    )
    assert STATE_MAPPINGS["Success"].iri == ontology_term_iri("Success")
    assert DERIVED_STATE_MAPPINGS["Satisfied"].iri == ontology_term_iri("Satisfied")
    assert DERIVED_STATE_PROPERTY_MAPPINGS["hasFulfillmentState"][0].iri == (
        ontology_term_iri("hasFulfillmentState")
    )


def test_session_evidence_envelope_preserves_sources_and_typed_evidence():
    envelope = SessionEvidenceEnvelope(
        sources=[ChatSource(id="print-1", type="Print", label="Tower base")],
        evidence=[
            SemanticEvidence(
                kind=EvidenceKind.instance_edge,
                label="used spool",
                ontology_iri=f"{ONTOLOGY_IRI}#usedSpool",
                edge_id="edge-1",
                from_node_id="print-1",
                to_node_id="spool-1",
                edge_type=EdgeType.used_spool,
            )
        ],
    )
    assert envelope.schema_version == "1.0"
    assert envelope.sources[0].id == "print-1"
    assert envelope.evidence[0].edge_type is EdgeType.used_spool


def test_chat_response_keeps_sources_and_defaults_additive_evidence():
    response = ChatResponse(
        reply="No matching prints found.",
        sources=[ChatSource(id="print-1", type="Print", label="Tower base")],
    )
    assert response.sources[0].label == "Tower base"
    assert response.evidence == []
