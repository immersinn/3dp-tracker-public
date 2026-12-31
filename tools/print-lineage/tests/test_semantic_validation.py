"""Focused tests for runtime semantic-contract validation."""

from __future__ import annotations

from dataclasses import replace

import pytest
from rdflib import BNode, URIRef
from rdflib.collection import Collection
from rdflib.namespace import OWL, RDF, RDFS

from lineage.models import EdgeType, NodeType, ProjectStatus
from lineage.ontology_resources import load_ontology
from lineage.semantic_contract import (
    DATATYPE_PROPERTY_MAPPINGS,
    OBJECT_PROPERTY_MAPPINGS,
    EdgeIdentity,
    LedgerStatus,
    OntologyTermKind,
    SemanticQueryCapability,
    TermLedgerEntry,
    ontology_term_iri,
)
from lineage.semantic_validation import (
    DEFAULT_SEMANTIC_CONTRACT,
    SemanticValidationError,
    _validate_derived_property_endpoint,
    _validate_derived_rules,
    _validate_metadata_path,
    _validate_metadata_paths,
    _validate_qualified_metadata_path,
    _validate_query_capabilities,
    _validate_state_normalizations,
    generate_semantic_context,
    validate_and_generate_semantic_context,
    validate_semantic_contract,
)


@pytest.fixture
def ontology_graph():
    return load_ontology()


def _error_codes(error: SemanticValidationError) -> set[str]:
    return {issue.code for issue in error.issues}


def test_packaged_ontology_and_default_contract_validate(ontology_graph):
    validate_semantic_contract(ontology_graph)


def test_validated_context_is_deterministic_and_endpoint_qualified(ontology_graph):
    context = validate_and_generate_semantic_context(ontology_graph)

    assert context == generate_semantic_context()
    assert "Print --printPartOfProject/PART_OF--> Project" in context
    assert "SlicedFile --printerProjectPartOf/PART_OF--> PrinterProject" in context
    assert "planned→Planned" in context
    assert "success→Success" in context
    assert "unstarted→Unstarted" in context
    assert "Print --completesPlan (derived)--> PlannedBoard" in context
    assert "describe_concept(local_term)" in context
    assert "get_board_execution_details(board_ids, exact_label, project_id)" in context


def test_validator_rejects_query_capability_contract_drift(ontology_graph):
    query_contracts = dict(DEFAULT_SEMANTIC_CONTRACT.query_capability_contracts)
    board_capability = SemanticQueryCapability.get_board_execution_details
    board_contract = query_contracts.pop(board_capability)
    query_contracts[board_capability] = replace(
        board_contract,
        handler_name="unknown_board_handler",
        capability=SemanticQueryCapability.get_project_execution_status,
    )
    contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        query_capability_contracts=query_contracts,
    )

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph, contract)

    assert "query_capability_key_mismatch" in _error_codes(error.value)
    assert "query_handler_name_mismatch" in _error_codes(error.value)


def test_validator_rejects_unknown_or_unregistered_approved_handler(ontology_graph):
    object_mappings = dict(DEFAULT_SEMANTIC_CONTRACT.object_property_mappings)
    targets = object_mappings["targets"][0]
    object_mappings["targets"] = (
        replace(targets, approved_handlers=(*targets.approved_handlers, "unknown")),
    )
    query_contracts = dict(DEFAULT_SEMANTIC_CONTRACT.query_capability_contracts)
    query_contracts.pop(SemanticQueryCapability.get_board_execution_details)
    contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        object_property_mappings=object_mappings,
        query_capability_contracts=query_contracts,
    )

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph, contract)

    codes = _error_codes(error.value)
    assert "unknown_approved_handler" in codes
    assert "unregistered_approved_handler" in codes
    assert "missing_query_capability" in codes


def test_validator_reports_unknown_capability_keys_and_missing_contracts(
    ontology_graph,
):
    query_contracts = dict(DEFAULT_SEMANTIC_CONTRACT.query_capability_contracts)
    query_contracts.pop(SemanticQueryCapability.get_project_execution_status)
    query_contracts["not_a_capability"] = query_contracts[
        SemanticQueryCapability.describe_concept
    ]
    object_mappings = dict(DEFAULT_SEMANTIC_CONTRACT.object_property_mappings)
    used_spool = object_mappings["usedSpool"][0]
    object_mappings["usedSpool"] = (
        replace(used_spool, approved_handlers=("not_a_capability",)),
    )
    contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        object_property_mappings=object_mappings,
        query_capability_contracts=query_contracts,
    )

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph, contract)

    codes = _error_codes(error.value)
    assert "unknown_query_capability" in codes
    assert "missing_query_capability" in codes
    assert "unknown_approved_handler" in codes


def test_validator_helpers_report_direct_contract_drift(ontology_graph):
    query_contracts = dict(DEFAULT_SEMANTIC_CONTRACT.query_capability_contracts)
    query_contracts.pop(SemanticQueryCapability.get_project_execution_status)
    query_contracts["not_a_capability"] = query_contracts[
        SemanticQueryCapability.describe_concept
    ]
    object_mappings = dict(DEFAULT_SEMANTIC_CONTRACT.object_property_mappings)
    used_spool = object_mappings["usedSpool"][0]
    object_mappings["usedSpool"] = (
        replace(used_spool, approved_handlers=("not_a_capability",)),
    )
    state_property_mappings = dict(DEFAULT_SEMANTIC_CONTRACT.state_property_mappings)
    bad_state_property = state_property_mappings["hasState"][0]
    state_property_mappings["hasState"] = (
        replace(bad_state_property, node_type="not_a_node_type"),
    )
    project_normalizations = dict(
        DEFAULT_SEMANTIC_CONTRACT.project_status_normalizations
    )
    project_normalizations.pop(ProjectStatus.planned)
    contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        object_property_mappings=object_mappings,
        project_status_normalizations=project_normalizations,
        query_capability_contracts=query_contracts,
        state_property_mappings=state_property_mappings,
    )

    issues: list = []
    _validate_query_capabilities(contract, issues)
    _validate_metadata_paths(contract, issues)
    _validate_state_normalizations(ontology_graph, contract, issues)
    _validate_derived_rules(ontology_graph, contract, issues)

    codes = {issue.code for issue in issues}
    assert "unknown_query_capability" in codes
    assert "missing_query_capability" in codes
    assert "unknown_approved_handler" in codes
    assert "invalid_state_node_type" in codes
    assert "missing_normalized_value" in codes


def test_validator_rejects_missing_and_duplicate_ledger_terms(ontology_graph):
    missing_term_contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        ledger=tuple(
            entry
            for entry in DEFAULT_SEMANTIC_CONTRACT.ledger
            if entry.local_term != "Project"
        ),
    )
    duplicate_term_contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        ledger=(
            *DEFAULT_SEMANTIC_CONTRACT.ledger,
            DEFAULT_SEMANTIC_CONTRACT.ledger[0],
        ),
    )

    with pytest.raises(SemanticValidationError) as missing_error:
        validate_semantic_contract(ontology_graph, missing_term_contract)
    with pytest.raises(SemanticValidationError) as duplicate_error:
        validate_semantic_contract(ontology_graph, duplicate_term_contract)

    assert "missing_ledger_term" in _error_codes(missing_error.value)
    assert "mapped_term_missing_from_ledger" in _error_codes(missing_error.value)
    assert "duplicate_ledger_term" in _error_codes(duplicate_error.value)


def test_validator_rejects_undeclared_and_nonmapped_ledger_entries(ontology_graph):
    ledger = list(DEFAULT_SEMANTIC_CONTRACT.ledger)
    project_index = next(
        index for index, entry in enumerate(ledger) if entry.local_term == "Project"
    )
    ledger[project_index] = replace(
        ledger[project_index], status=LedgerStatus.intentionally_future
    )
    ledger.append(
        TermLedgerEntry(
            "NoRuntimeTerm",
            OntologyTermKind.class_,
            LedgerStatus.mapped,
            "Deliberate test drift.",
        )
    )
    contract = replace(DEFAULT_SEMANTIC_CONTRACT, ledger=tuple(ledger))

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph, contract)

    assert "undeclared_ledger_term" in _error_codes(error.value)
    assert "mapped_term_not_ledgered_as_mapped" in _error_codes(error.value)


def test_validator_rejects_wrong_rdf_kind_for_mapped_iri(ontology_graph):
    project_iri = URIRef(ontology_term_iri("Project"))
    ontology_graph.remove((project_iri, RDF.type, OWL.Class))
    ontology_graph.add((project_iri, RDF.type, OWL.ObjectProperty))

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph)

    assert "ledger_kind_mismatch" in _error_codes(error.value)
    assert "mapped_iri_kind_mismatch" in _error_codes(error.value)


def test_validator_rejects_runtime_node_type_drift(ontology_graph):
    class_mappings = dict(DEFAULT_SEMANTIC_CONTRACT.class_mappings)
    class_mappings["Project"] = replace(
        class_mappings["Project"], node_type=NodeType.build_part
    )
    contract = replace(DEFAULT_SEMANTIC_CONTRACT, class_mappings=class_mappings)

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph, contract)

    assert "duplicate_node_type_mapping" in _error_codes(error.value)
    assert "missing_node_type_mapping" in _error_codes(error.value)


def test_validator_rejects_invalid_runtime_member_and_mapping_key(ontology_graph):
    class_mappings = dict(DEFAULT_SEMANTIC_CONTRACT.class_mappings)
    project_mapping = class_mappings.pop("Project")
    class_mappings["IncorrectKey"] = replace(project_mapping, node_type="NotANodeType")
    contract = replace(DEFAULT_SEMANTIC_CONTRACT, class_mappings=class_mappings)

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph, contract)

    assert "class_mapping_key_mismatch" in _error_codes(error.value)
    assert "invalid_node_type" in _error_codes(error.value)


def test_validator_rejects_conflated_part_of_endpoints(ontology_graph):
    object_mappings = dict(DEFAULT_SEMANTIC_CONTRACT.object_property_mappings)
    print_part_of = object_mappings["printPartOfProject"][0]
    object_mappings["printPartOfProject"] = (
        replace(
            print_part_of,
            identity=replace(
                print_part_of.identity,
                from_node_type=NodeType.sliced_file,
                to_node_type=NodeType.printer_project,
            ),
        ),
    )
    contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        object_property_mappings=object_mappings,
    )

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph, contract)

    assert "duplicate_edge_identity" in _error_codes(error.value)
    assert "edge_identity_index_mismatch" in _error_codes(error.value)


def test_validator_rejects_invalid_runtime_edge_members_without_crashing(
    ontology_graph,
):
    object_mappings = dict(DEFAULT_SEMANTIC_CONTRACT.object_property_mappings)
    used_spool = object_mappings["usedSpool"][0]
    object_mappings["usedSpool"] = (
        replace(
            used_spool,
            identity=EdgeIdentity("NOT_AN_EDGE_TYPE", NodeType.print_, "NotANode"),
        ),
    )
    contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        object_property_mappings=object_mappings,
    )

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph, contract)

    assert "invalid_edge_type" in _error_codes(error.value)
    assert "invalid_edge_endpoint" in _error_codes(error.value)


def test_validator_rejects_endpoint_mapping_absent_from_index(ontology_graph):
    object_mappings = dict(DEFAULT_SEMANTIC_CONTRACT.object_property_mappings)
    print_part_of = object_mappings["printPartOfProject"][0]
    object_mappings["printPartOfProject"] = (
        replace(
            print_part_of,
            identity=EdgeIdentity(
                EdgeType.part_of,
                NodeType.sliced_file,
                NodeType.project,
            ),
        ),
    )
    contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        object_property_mappings=object_mappings,
    )

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph, contract)

    assert "edge_identity_missing_from_index" in _error_codes(error.value)


def test_validator_rejects_incompatible_object_property_range(ontology_graph):
    used_spool_iri = URIRef(ontology_term_iri("usedSpool"))
    ontology_graph.add(
        (used_spool_iri, RDFS.range, URIRef(ontology_term_iri("CADFile")))
    )

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph)

    assert "object_property_range_mismatch" in _error_codes(error.value)


def test_validator_accepts_union_object_property_endpoints(ontology_graph):
    used_spool_iri = URIRef(ontology_term_iri("usedSpool"))
    print_iri = URIRef(ontology_term_iri("Print"))
    spool_iri = URIRef(ontology_term_iri("FilamentSpool"))
    cad_iri = URIRef(ontology_term_iri("CADFile"))

    for predicate, members in (
        (RDFS.domain, (print_iri, cad_iri)),
        (RDFS.range, (spool_iri, cad_iri)),
    ):
        ontology_graph.remove((used_spool_iri, predicate, None))
        union = BNode()
        union_members = BNode()
        ontology_graph.add((used_spool_iri, predicate, union))
        ontology_graph.add((union, OWL.unionOf, union_members))
        Collection(ontology_graph, union_members, members)

    validate_semantic_contract(ontology_graph)


def test_validator_accepts_subclass_object_property_endpoint(ontology_graph):
    used_spool_iri = URIRef(ontology_term_iri("usedSpool"))
    print_iri = URIRef(ontology_term_iri("Print"))
    print_step_iri = URIRef(ontology_term_iri("PrintStep"))
    ontology_graph.remove((used_spool_iri, RDFS.domain, print_iri))
    ontology_graph.add((used_spool_iri, RDFS.domain, print_step_iri))

    validate_semantic_contract(ontology_graph)


def test_validator_rejects_reversed_object_property_endpoints(ontology_graph):
    object_mappings = dict(DEFAULT_SEMANTIC_CONTRACT.object_property_mappings)
    used_spool = object_mappings["usedSpool"][0]
    reversed_mapping = replace(
        used_spool,
        identity=EdgeIdentity(
            EdgeType.used_spool,
            NodeType.filament_spool,
            NodeType.print_,
        ),
    )
    object_mappings["usedSpool"] = (reversed_mapping,)
    contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        object_property_mappings=object_mappings,
        edge_mappings_by_identity={
            mapping.identity: mapping
            for mappings in object_mappings.values()
            for mapping in mappings
        },
    )

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph, contract)

    codes = _error_codes(error.value)
    assert "object_property_domain_mismatch" in codes
    assert "object_property_range_mismatch" in codes
    assert "edge_identity_index_mismatch" not in codes


def test_validator_rejects_invalid_pydantic_and_edge_property_paths(ontology_graph):
    class_mappings = dict(DEFAULT_SEMANTIC_CONTRACT.class_mappings)
    class_mappings["Project"] = replace(
        class_mappings["Project"], metadata_paths=("meta.not_a_field",)
    )
    datatype_mappings = dict(DATATYPE_PROPERTY_MAPPINGS)
    datatype_mappings["sequenceIndex"] = replace(
        datatype_mappings["sequenceIndex"],
        storage_paths=("edge[NOT_AN_EDGE].props.sequence",),
    )
    contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        class_mappings=class_mappings,
        datatype_property_mappings=datatype_mappings,
    )

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph, contract)

    assert "unknown_metadata_field" in _error_codes(error.value)
    assert "invalid_edge_property_type" in _error_codes(error.value)


def test_validator_rejects_invalid_qualified_and_edge_property_paths(ontology_graph):
    datatype_mappings = dict(DATATYPE_PROPERTY_MAPPINGS)
    datatype_mappings["sequenceIndex"] = replace(
        datatype_mappings["sequenceIndex"],
        storage_paths=(
            "UnknownNode.meta.sequence",
            "edge[REQUIRES_BOARD].props.not-a-name",
        ),
    )
    contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        datatype_property_mappings=datatype_mappings,
    )

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph, contract)

    assert "invalid_qualified_metadata_path" in _error_codes(error.value)
    assert "invalid_edge_property_name" in _error_codes(error.value)


def test_validator_requires_every_normalized_project_and_print_value(ontology_graph):
    project_normalizations = dict(
        DEFAULT_SEMANTIC_CONTRACT.project_status_normalizations
    )
    project_normalizations.pop(ProjectStatus.planned)
    contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        project_status_normalizations=project_normalizations,
    )

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph, contract)

    assert "missing_normalized_value" in _error_codes(error.value)
    assert "state_mapping_without_normalization" in _error_codes(error.value)
    assert "state_property_coverage_mismatch" in _error_codes(error.value)


def test_validator_rejects_invalid_normalized_state_iri(ontology_graph):
    project_normalizations = dict(
        DEFAULT_SEMANTIC_CONTRACT.project_status_normalizations
    )
    project_normalizations[ProjectStatus.planned] = "https://example.test/Planned"
    contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        project_status_normalizations=project_normalizations,
    )

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph, contract)

    assert "invalid_normalized_state_iri" in _error_codes(error.value)
    assert "state_mapping_without_normalization" in _error_codes(error.value)


def test_validator_rejects_invalid_derived_rule_axioms(ontology_graph):
    completes_plan = URIRef(ontology_term_iri("completesPlan"))
    satisfies_plan = URIRef(ontology_term_iri("satisfiesPlan"))
    completed_by = URIRef(ontology_term_iri("completedBy"))
    ontology_graph.remove((completes_plan, RDFS.subPropertyOf, satisfies_plan))
    ontology_graph.remove((completed_by, OWL.inverseOf, completes_plan))

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph)

    assert "derived_rule_subproperty_mismatch" in _error_codes(error.value)
    assert "derived_rule_inverse_mismatch" in _error_codes(error.value)


def test_validator_rejects_invalid_derived_rule_requirements(ontology_graph):
    rules = dict(DEFAULT_SEMANTIC_CONTRACT.derived_relationship_rules)
    rule = rules["planned_board_fulfillment"]
    rules[rule.name] = replace(
        rule,
        required_edges=rule.required_edges[:-1],
        required_metadata=(
            replace(rule.required_metadata[0], expected_value="partial"),
        ),
    )
    contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        derived_relationship_rules=rules,
    )

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph, contract)

    assert "derived_rule_edge_requirements_mismatch" in _error_codes(error.value)
    assert "derived_rule_metadata_requirements_mismatch" in _error_codes(error.value)


def test_validator_rejects_invalid_derived_state_mapping(ontology_graph):
    state_mappings = dict(DEFAULT_SEMANTIC_CONTRACT.derived_state_mappings)
    state_mappings["Satisfied"] = replace(
        state_mappings["Satisfied"],
        rule_name="unknown_rule",
    )
    property_mappings = dict(DEFAULT_SEMANTIC_CONTRACT.derived_state_property_mappings)
    property_mapping = property_mappings["hasFulfillmentState"][0]
    property_mappings["hasFulfillmentState"] = (
        replace(property_mapping, state_terms=("Unstarted", "Attempted")),
    )
    contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        derived_state_mappings=state_mappings,
        derived_state_property_mappings=property_mappings,
    )

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph, contract)

    assert "derived_state_unknown_rule" in _error_codes(error.value)
    assert "derived_state_property_coverage_mismatch" in _error_codes(error.value)


def test_validation_errors_are_sorted_and_actionable(ontology_graph):
    object_mappings = dict(OBJECT_PROPERTY_MAPPINGS)
    object_mappings["printPartOfProject"] = ()
    contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        object_property_mappings=object_mappings,
    )

    with pytest.raises(SemanticValidationError) as error:
        validate_semantic_contract(ontology_graph, contract)

    assert error.value.issues == tuple(sorted(error.value.issues))
    assert str(error.value).startswith("Semantic contract validation failed:\n- [")
    assert EdgeType.part_of.value in str(error.value)


def test_validator_helper_branches_cover_missing_contracts_and_direct_path_checks(
    ontology_graph,
):
    issues: list = []
    assert _validate_metadata_paths is not None
    _validate_qualified_metadata_path("term", "bad.path", issues)
    _validate_metadata_path("term", NodeType.project, "meta.nested.field", issues)
    _validate_derived_property_endpoint(
        ontology_graph,
        DEFAULT_SEMANTIC_CONTRACT,
        "NoSuchProperty",
        NodeType.project,
        RDFS.domain,
        "domain",
        issues,
    )

    bad_rule = dict(DEFAULT_SEMANTIC_CONTRACT.derived_relationship_rules)[
        "planned_board_fulfillment"
    ]
    bad_contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        derived_relationship_rules={
            **DEFAULT_SEMANTIC_CONTRACT.derived_relationship_rules,
            "planned_board_fulfillment": replace(
                bad_rule,
                required_edges=(
                    EdgeIdentity(
                        EdgeType.used_spool,
                        NodeType.project,
                        NodeType.gcode_file,
                    ),
                ),
                required_metadata=(
                    replace(
                        bad_rule.required_metadata[0],
                        node_type="not_a_node_type",
                    ),
                ),
            ),
        },
    )
    _validate_metadata_paths(bad_contract, issues)
    _validate_derived_rules(ontology_graph, bad_contract, issues)

    codes = {issue.code for issue in issues}
    assert "invalid_qualified_metadata_path" in codes
    assert "invalid_metadata_path" in codes
    assert "derived_property_domain_mismatch" in codes
    assert "invalid_derived_metadata_node_type" in codes
    assert "derived_rule_unmapped_edge" in codes
    assert "derived_rule_edge_requirements_mismatch" in codes

    bad_normalizations = dict(DEFAULT_SEMANTIC_CONTRACT.project_status_normalizations)
    bad_normalizations["not_a_status"] = "https://example.test/Unstarted"
    bad_normalizations[ProjectStatus.planned] = "https://example.test/Planned"
    bad_contract = replace(
        DEFAULT_SEMANTIC_CONTRACT,
        project_status_normalizations=bad_normalizations,
    )
    validation_issues: list = []
    _validate_state_normalizations(
        ontology_graph,
        bad_contract,
        validation_issues,
    )
    normalized_codes = {issue.code for issue in validation_issues}
    assert "unknown_normalized_value" in normalized_codes
    assert "invalid_normalized_state_iri" in normalized_codes
