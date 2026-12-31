"""Validate and summarize the ontology-to-runtime semantic mapping."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import Enum

from pydantic import BaseModel
from rdflib import Graph, URIRef
from rdflib.collection import Collection
from rdflib.namespace import OWL, RDF, RDFS

from .models import NODE_META_SCHEMAS, Edge, EdgeType, NodeType, ProjectStatus
from .semantic_contract import (
    CLASS_MAPPINGS,
    DATATYPE_PROPERTY_MAPPINGS,
    DERIVED_RELATIONSHIP_RULES,
    DERIVED_STATE_MAPPINGS,
    DERIVED_STATE_PROPERTY_MAPPINGS,
    EDGE_MAPPINGS_BY_IDENTITY,
    LOCAL_TERM_LEDGER,
    OBJECT_PROPERTY_MAPPINGS,
    ONTOLOGY_NAMESPACE,
    PLAN_FULFILLMENT_STATE_NORMALIZATIONS,
    PRINT_RESULT_NORMALIZATIONS,
    PROJECT_STATUS_NORMALIZATIONS,
    QUERY_CAPABILITY_CONTRACTS,
    STATE_MAPPINGS,
    STATE_PROPERTY_MAPPINGS,
    ClassMapping,
    DatatypePropertyMapping,
    DerivedRelationshipRule,
    DerivedStateMapping,
    DerivedStatePropertyMapping,
    EdgeIdentity,
    LedgerStatus,
    ObjectPropertyMapping,
    PlanFulfillmentState,
    PrintResult,
    QueryCapabilityContract,
    SemanticQueryCapability,
    StateMapping,
    StatePropertyMapping,
    TermLedgerEntry,
    ontology_term_iri,
)


@dataclass(frozen=True, order=True)
class SemanticValidationIssue:
    """One deterministic semantic-contract validation failure."""

    code: str
    term: str
    detail: str

    def __str__(self) -> str:
        return f"[{self.code}] {self.term}: {self.detail}"


class SemanticValidationError(RuntimeError):
    """Raised when an ontology graph and semantic mapping drift apart."""

    def __init__(self, issues: Iterable[SemanticValidationIssue]) -> None:
        self.issues = tuple(sorted(issues))
        message = "Semantic contract validation failed:\n" + "\n".join(
            f"- {issue}" for issue in self.issues
        )
        super().__init__(message)


@dataclass(frozen=True)
class SemanticContract:
    """The explicit mapping declarations checked before agent initialization."""

    namespace: str
    class_mappings: Mapping[str, ClassMapping]
    object_property_mappings: Mapping[str, tuple[ObjectPropertyMapping, ...]]
    edge_mappings_by_identity: Mapping[EdgeIdentity, ObjectPropertyMapping]
    datatype_property_mappings: Mapping[str, DatatypePropertyMapping]
    state_mappings: Mapping[str, StateMapping]
    state_property_mappings: Mapping[str, tuple[StatePropertyMapping, ...]]
    derived_state_mappings: Mapping[str, DerivedStateMapping]
    derived_state_property_mappings: Mapping[
        str, tuple[DerivedStatePropertyMapping, ...]
    ]
    derived_relationship_rules: Mapping[str, DerivedRelationshipRule]
    project_status_normalizations: Mapping[ProjectStatus, str]
    print_result_normalizations: Mapping[PrintResult, str]
    plan_fulfillment_state_normalizations: Mapping[PlanFulfillmentState, str]
    query_capability_contracts: Mapping[
        SemanticQueryCapability, QueryCapabilityContract
    ]
    ledger: tuple[TermLedgerEntry, ...]


DEFAULT_SEMANTIC_CONTRACT = SemanticContract(
    namespace=ONTOLOGY_NAMESPACE,
    class_mappings=CLASS_MAPPINGS,
    object_property_mappings=OBJECT_PROPERTY_MAPPINGS,
    edge_mappings_by_identity=EDGE_MAPPINGS_BY_IDENTITY,
    datatype_property_mappings=DATATYPE_PROPERTY_MAPPINGS,
    state_mappings=STATE_MAPPINGS,
    state_property_mappings=STATE_PROPERTY_MAPPINGS,
    derived_state_mappings=DERIVED_STATE_MAPPINGS,
    derived_state_property_mappings=DERIVED_STATE_PROPERTY_MAPPINGS,
    derived_relationship_rules=DERIVED_RELATIONSHIP_RULES,
    project_status_normalizations=PROJECT_STATUS_NORMALIZATIONS,
    print_result_normalizations=PRINT_RESULT_NORMALIZATIONS,
    plan_fulfillment_state_normalizations=PLAN_FULFILLMENT_STATE_NORMALIZATIONS,
    query_capability_contracts=QUERY_CAPABILITY_CONTRACTS,
    ledger=tuple(LOCAL_TERM_LEDGER.values()),
)

_RDF_KIND_TYPES = {
    "class": OWL.Class,
    "object_property": OWL.ObjectProperty,
    "datatype_property": OWL.DatatypeProperty,
}


def validate_semantic_contract(
    graph: Graph, contract: SemanticContract = DEFAULT_SEMANTIC_CONTRACT
) -> None:
    """Raise a deterministic error when the semantic mapping is not trustworthy."""
    issues: list[SemanticValidationIssue] = []
    ledger_by_term = _validate_ledger(graph, contract, issues)
    _validate_mapping_terms(graph, contract, ledger_by_term, issues)
    _validate_runtime_mappings(contract, issues)
    _validate_object_property_endpoints(graph, contract, issues)
    _validate_metadata_paths(contract, issues)
    _validate_state_normalizations(graph, contract, issues)
    _validate_derived_rules(graph, contract, issues)
    _validate_query_capabilities(contract, issues)

    if issues:
        raise SemanticValidationError(issues)


def validate_and_generate_semantic_context(
    graph: Graph, contract: SemanticContract = DEFAULT_SEMANTIC_CONTRACT
) -> str:
    """Validate the mapping and return its concise, deterministic prompt context."""
    validate_semantic_contract(graph, contract)
    return generate_semantic_context(contract)


def generate_semantic_context(
    contract: SemanticContract = DEFAULT_SEMANTIC_CONTRACT,
) -> str:
    """Generate prompt context only from reviewed mapping declarations."""
    concepts = "; ".join(
        f"{mapping.local_term} ({mapping.node_type.value})"
        for mapping in sorted(
            contract.class_mappings.values(), key=lambda mapping: mapping.local_term
        )
    )
    relationships = "; ".join(
        (
            f"{mapping.identity.from_node_type.value} --{mapping.local_term}/"
            f"{mapping.identity.edge_type.value}--> "
            f"{mapping.identity.to_node_type.value}"
        )
        for mapping in sorted(
            _object_mappings(contract),
            key=lambda mapping: (
                mapping.local_term,
                mapping.identity.from_node_type.value,
                mapping.identity.to_node_type.value,
            ),
        )
    )
    project_states = _normalization_context(
        contract.project_status_normalizations, ProjectStatus
    )
    print_states = _normalization_context(
        contract.print_result_normalizations, PrintResult
    )
    fulfillment_states = _normalization_context(
        contract.plan_fulfillment_state_normalizations,
        PlanFulfillmentState,
    )
    derived_relationships = "; ".join(
        (
            f"{rule.from_node_type.value} --{rule.local_term} (derived)--> "
            f"{rule.to_node_type.value}"
        )
        for rule in sorted(
            contract.derived_relationship_rules.values(),
            key=lambda rule: rule.name,
        )
    )
    handlers = "; ".join(
        f"{capability.handler_name}({', '.join(capability.accepts)})"
        for capability in sorted(
            contract.query_capability_contracts.values(),
            key=lambda capability: capability.handler_name,
        )
    )
    future_terms = ", ".join(
        entry.local_term
        for entry in sorted(contract.ledger, key=lambda entry: entry.local_term)
        if entry.status is not LedgerStatus.mapped
    )

    return "\n".join(
        (
            f"Semantic ontology namespace: {contract.namespace}",
            f"Mapped node concepts: {concepts}.",
            f"Approved relationships: {relationships}.",
            (
                "Normalized states: "
                f"Project.meta.status ({project_states}); "
                f"Print.meta.result ({print_states}); "
                f"PlannedBoard fulfillment ({fulfillment_states})."
            ),
            f"Approved derived relationships: {derived_relationships}.",
            f"Approved fixed handlers: {handlers}.",
            (
                "No runtime data is recorded for future or unsupported terms: "
                f"{future_terms}."
            ),
        )
    )


def _validate_ledger(
    graph: Graph,
    contract: SemanticContract,
    issues: list[SemanticValidationIssue],
) -> dict[str, TermLedgerEntry]:
    ledger_by_term: dict[str, TermLedgerEntry] = {}
    for entry in contract.ledger:
        existing = ledger_by_term.get(entry.local_term)
        if existing is not None:
            _issue(
                issues,
                "duplicate_ledger_term",
                entry.local_term,
                "The term appears more than once in the ledger.",
            )
            continue
        ledger_by_term[entry.local_term] = entry

    declared_terms = _declared_local_terms(graph, contract.namespace)
    for term, kinds in sorted(declared_terms.items()):
        entry = ledger_by_term.get(term)
        if entry is None:
            _issue(
                issues,
                "missing_ledger_term",
                term,
                f"Declared ontology kind(s): {', '.join(sorted(kinds))}.",
            )
            continue
        if entry.kind.value not in kinds:
            _issue(
                issues,
                "ledger_kind_mismatch",
                term,
                (
                    f"Ledger records {entry.kind.value}; ontology declares "
                    f"{', '.join(sorted(kinds))}."
                ),
            )

    for term, entry in sorted(ledger_by_term.items()):
        if term not in declared_terms:
            _issue(
                issues,
                "undeclared_ledger_term",
                term,
                f"Ledger records {entry.kind.value}, but the IRI is not declared.",
            )

    return ledger_by_term


def _validate_mapping_terms(
    graph: Graph,
    contract: SemanticContract,
    ledger: Mapping[str, TermLedgerEntry],
    issues: list[SemanticValidationIssue],
) -> None:
    mappings: list[tuple[str, str]] = [
        *(
            ("class", mapping.local_term)
            for mapping in contract.class_mappings.values()
        ),
        *(
            ("object_property", mapping.local_term)
            for mapping in _object_mappings(contract)
        ),
        *(
            ("datatype_property", mapping.local_term)
            for mapping in contract.datatype_property_mappings.values()
        ),
        *(
            ("state", mapping.local_term)
            for mapping in contract.state_mappings.values()
        ),
        *(
            ("object_property", mapping.local_term)
            for mapping in _state_property_mappings(contract)
        ),
        *(
            ("state", mapping.local_term)
            for mapping in contract.derived_state_mappings.values()
        ),
        *(
            ("object_property", mapping.local_term)
            for mapping in _derived_state_property_mappings(contract)
        ),
        *(
            ("object_property", term)
            for rule in contract.derived_relationship_rules.values()
            for term in (rule.local_term, rule.inverse_local_term)
        ),
    ]
    for expected_kind, term in mappings:
        entry = ledger.get(term)
        if entry is None:
            _issue(
                issues,
                "mapped_term_missing_from_ledger",
                term,
                "A mapping declaration requires a ledger entry.",
            )
        elif entry.status is not LedgerStatus.mapped:
            _issue(
                issues,
                "mapped_term_not_ledgered_as_mapped",
                term,
                f"Ledger status is {entry.status.value}.",
            )

        kinds = _term_kinds(graph, URIRef(f"{contract.namespace}{term}"))
        if expected_kind not in kinds:
            rendered_kinds = ", ".join(sorted(kinds)) or "not declared"
            _issue(
                issues,
                "mapped_iri_kind_mismatch",
                term,
                f"Expected {expected_kind}; ontology declares {rendered_kinds}.",
            )


def _validate_runtime_mappings(
    contract: SemanticContract, issues: list[SemanticValidationIssue]
) -> None:
    seen_node_types: set[NodeType] = set()
    for key, mapping in sorted(contract.class_mappings.items()):
        if key != mapping.local_term:
            _issue(
                issues,
                "class_mapping_key_mismatch",
                key,
                f"Mapping declares local term {mapping.local_term}.",
            )
        if not isinstance(mapping.node_type, NodeType):
            _issue(
                issues,
                "invalid_node_type",
                mapping.local_term,
                f"{mapping.node_type!r} is not a NodeType member.",
            )
            continue
        if mapping.node_type in seen_node_types:
            _issue(
                issues,
                "duplicate_node_type_mapping",
                mapping.local_term,
                f"{mapping.node_type.value} is mapped more than once.",
            )
        seen_node_types.add(mapping.node_type)

    for node_type in sorted(
        set(NodeType) - seen_node_types, key=lambda item: item.value
    ):
        _issue(
            issues,
            "missing_node_type_mapping",
            node_type.value,
            "Runtime NodeType has no ontology class mapping.",
        )

    mappings = _object_mappings(contract)
    seen_identities: set[EdgeIdentity] = set()
    mapped_edge_types: set[EdgeType] = set()
    valid_mappings: list[ObjectPropertyMapping] = []
    for mapping in mappings:
        identity = mapping.identity
        valid_identity = True
        if not isinstance(identity.edge_type, EdgeType):
            _issue(
                issues,
                "invalid_edge_type",
                mapping.local_term,
                f"{identity.edge_type!r} is not an EdgeType member.",
            )
            valid_identity = False
        else:
            mapped_edge_types.add(identity.edge_type)
        for endpoint_name, endpoint in (
            ("from", identity.from_node_type),
            ("to", identity.to_node_type),
        ):
            if not isinstance(endpoint, NodeType):
                _issue(
                    issues,
                    "invalid_edge_endpoint",
                    mapping.local_term,
                    f"{endpoint_name} endpoint {endpoint!r} is not a NodeType member.",
                )
                valid_identity = False
        if not valid_identity:
            continue
        valid_mappings.append(mapping)
        if identity in seen_identities:
            _issue(
                issues,
                "duplicate_edge_identity",
                mapping.local_term,
                "Two ontology properties share the same edge type and endpoints.",
            )
        seen_identities.add(identity)

    for edge_type in sorted(
        set(EdgeType) - mapped_edge_types, key=lambda item: item.value
    ):
        _issue(
            issues,
            "missing_edge_type_mapping",
            edge_type.value,
            "Runtime EdgeType has no endpoint-qualified ontology mapping.",
        )

    mapping_by_identity = {mapping.identity: mapping for mapping in valid_mappings}
    indexed_identities = set(contract.edge_mappings_by_identity)
    mapping_identities = set(mapping_by_identity)
    for identity in sorted(
        mapping_identities - indexed_identities, key=_edge_identity_label
    ):
        _issue(
            issues,
            "edge_identity_missing_from_index",
            _edge_identity_label(identity),
            "An object-property mapping is absent from the endpoint-qualified index.",
        )
    for identity in sorted(
        indexed_identities - mapping_identities, key=_edge_identity_label
    ):
        _issue(
            issues,
            "edge_identity_missing_from_mappings",
            _edge_identity_label(identity),
            "The endpoint-qualified index has no object-property mapping.",
        )
    if mapping_by_identity != dict(contract.edge_mappings_by_identity):
        _issue(
            issues,
            "edge_identity_index_mismatch",
            "edge_mappings_by_identity",
            (
                "The endpoint-qualified edge index does not match "
                "object-property mappings."
            ),
        )


def _validate_query_capabilities(
    contract: SemanticContract, issues: list[SemanticValidationIssue]
) -> None:
    expected_capabilities = set(SemanticQueryCapability)
    registered_capabilities: set[SemanticQueryCapability] = set()
    handler_names: set[str] = set()

    for key, capability in contract.query_capability_contracts.items():
        if not isinstance(key, SemanticQueryCapability):
            _issue(
                issues,
                "unknown_query_capability",
                str(key),
                "Query capability key is not a SemanticQueryCapability member.",
            )
            continue
        registered_capabilities.add(key)
        if not isinstance(capability.capability, SemanticQueryCapability):
            _issue(
                issues,
                "unknown_query_handler_capability",
                capability.handler_name,
                (f"{capability.capability!r} is not a SemanticQueryCapability member."),
            )
        elif capability.capability is not key:
            _issue(
                issues,
                "query_capability_key_mismatch",
                key.value,
                f"Contract declares capability {capability.capability.value}.",
            )
        if capability.handler_name != key.value:
            _issue(
                issues,
                "query_handler_name_mismatch",
                key.value,
                f"Approved public handler is {capability.handler_name!r}.",
            )
        if capability.handler_name in handler_names:
            _issue(
                issues,
                "duplicate_query_handler",
                capability.handler_name,
                "More than one query capability uses this public handler name.",
            )
        handler_names.add(capability.handler_name)

    for capability in sorted(
        expected_capabilities - registered_capabilities, key=lambda item: item.value
    ):
        _issue(
            issues,
            "missing_query_capability",
            capability.value,
            "SemanticQueryCapability has no QueryCapabilityContract.",
        )

    for mapping in _object_mappings(contract):
        for approved_handler in mapping.approved_handlers:
            if not isinstance(approved_handler, SemanticQueryCapability):
                _issue(
                    issues,
                    "unknown_approved_handler",
                    _object_mapping_label(mapping),
                    f"{approved_handler!r} is not a SemanticQueryCapability member.",
                )
            elif approved_handler not in registered_capabilities:
                _issue(
                    issues,
                    "unregistered_approved_handler",
                    _object_mapping_label(mapping),
                    (f"{approved_handler.value} has no QueryCapabilityContract."),
                )


def _validate_metadata_paths(
    contract: SemanticContract, issues: list[SemanticValidationIssue]
) -> None:
    for mapping in contract.class_mappings.values():
        if not isinstance(mapping.node_type, NodeType):
            continue
        for path in mapping.metadata_paths:
            _validate_metadata_path(mapping.local_term, mapping.node_type, path, issues)

    for mapping in contract.datatype_property_mappings.values():
        for path in mapping.storage_paths:
            if path.startswith("edge["):
                _validate_edge_property_path(mapping.local_term, path, contract, issues)
            else:
                _validate_qualified_metadata_path(mapping.local_term, path, issues)

    for mapping in contract.state_mappings.values():
        _validate_qualified_metadata_path(
            mapping.local_term, mapping.storage_path, issues
        )

    for mapping in _state_property_mappings(contract):
        if not isinstance(mapping.node_type, NodeType):
            _issue(
                issues,
                "invalid_state_node_type",
                mapping.local_term,
                f"{mapping.node_type!r} is not a NodeType member.",
            )
            continue
        _validate_metadata_path(
            mapping.local_term, mapping.node_type, mapping.storage_path, issues
        )

    for rule in contract.derived_relationship_rules.values():
        for predicate in rule.required_metadata:
            if not isinstance(predicate.node_type, NodeType):
                _issue(
                    issues,
                    "invalid_derived_metadata_node_type",
                    rule.name,
                    f"{predicate.node_type!r} is not a NodeType member.",
                )
                continue
            _validate_metadata_path(
                rule.name,
                predicate.node_type,
                predicate.metadata_path,
                issues,
            )


def _validate_object_property_endpoints(
    graph: Graph,
    contract: SemanticContract,
    issues: list[SemanticValidationIssue],
) -> None:
    class_terms_by_node_type = {
        mapping.node_type: URIRef(mapping.iri)
        for mapping in contract.class_mappings.values()
        if isinstance(mapping.node_type, NodeType)
    }
    for mapping in _object_mappings(contract):
        identity = mapping.identity
        if not isinstance(identity.from_node_type, NodeType) or not isinstance(
            identity.to_node_type, NodeType
        ):
            continue
        _validate_object_property_endpoint(
            graph,
            mapping,
            "domain",
            class_terms_by_node_type.get(identity.from_node_type),
            issues,
        )
        _validate_object_property_endpoint(
            graph,
            mapping,
            "range",
            class_terms_by_node_type.get(identity.to_node_type),
            issues,
        )


def _validate_object_property_endpoint(
    graph: Graph,
    mapping: ObjectPropertyMapping,
    endpoint_name: str,
    endpoint_class: URIRef | None,
    issues: list[SemanticValidationIssue],
) -> None:
    if endpoint_class is None:
        return
    predicate = RDFS.domain if endpoint_name == "domain" else RDFS.range
    constraints = tuple(graph.objects(URIRef(mapping.iri), predicate))
    for constraint in constraints:
        alternatives = _class_constraint_alternatives(graph, constraint)
        if alternatives and any(
            _is_subclass_or_same(graph, endpoint_class, alternative)
            for alternative in alternatives
        ):
            continue
        _issue(
            issues,
            f"object_property_{endpoint_name}_mismatch",
            _object_mapping_label(mapping),
            (
                f"{endpoint_name.title()} endpoint maps to "
                f"{str(endpoint_class).rsplit('#', maxsplit=1)[-1]}, "
                "but the ontology requires "
                f"{_class_constraint_label(alternatives, constraint)}."
            ),
        )


def _class_constraint_alternatives(
    graph: Graph, constraint: object
) -> tuple[URIRef, ...]:
    union_head = graph.value(constraint, OWL.unionOf)
    if union_head is not None:
        return tuple(
            member
            for member in Collection(graph, union_head)
            if isinstance(member, URIRef)
        )
    if isinstance(constraint, URIRef):
        return (constraint,)
    return ()


def _is_subclass_or_same(
    graph: Graph, actual_class: URIRef, expected_class: URIRef
) -> bool:
    pending = [actual_class]
    visited: set[URIRef] = set()
    while pending:
        current = pending.pop()
        if current == expected_class:
            return True
        if current in visited:
            continue
        visited.add(current)
        pending.extend(
            parent
            for parent in graph.objects(current, RDFS.subClassOf)
            if isinstance(parent, URIRef)
        )
    return False


def _class_constraint_label(
    alternatives: tuple[URIRef, ...], constraint: object
) -> str:
    if alternatives:
        return " or ".join(str(alternative) for alternative in alternatives)
    return str(constraint)


def _object_mapping_label(mapping: ObjectPropertyMapping) -> str:
    identity = mapping.identity
    return (
        f"{mapping.local_term} "
        f"({identity.from_node_type.value}->{identity.to_node_type.value})"
    )


def _validate_state_normalizations(
    graph: Graph,
    contract: SemanticContract,
    issues: list[SemanticValidationIssue],
) -> None:
    _validate_normalization_values(
        graph,
        contract,
        contract.project_status_normalizations,
        ProjectStatus,
        "Project.meta.status",
        issues,
    )
    _validate_normalization_values(
        graph,
        contract,
        contract.print_result_normalizations,
        PrintResult,
        "Print.meta.result",
        issues,
    )

    expected_state_terms = {
        _local_term(iri, contract.namespace)
        for iri in (
            *contract.project_status_normalizations.values(),
            *contract.print_result_normalizations.values(),
        )
        if _local_term(iri, contract.namespace) is not None
    }
    actual_state_terms = set(contract.state_mappings)
    for term in sorted(expected_state_terms - actual_state_terms):
        _issue(
            issues,
            "normalization_without_state_mapping",
            term,
            "A normalized runtime value has no StateMapping.",
        )
    for term in sorted(actual_state_terms - expected_state_terms):
        _issue(
            issues,
            "state_mapping_without_normalization",
            term,
            "The StateMapping is not reachable from a normalized runtime value.",
        )

    expected_by_node = {
        NodeType.project: {
            _local_term(iri, contract.namespace)
            for iri in contract.project_status_normalizations.values()
            if _local_term(iri, contract.namespace) is not None
        },
        NodeType.print_: {
            _local_term(iri, contract.namespace)
            for iri in contract.print_result_normalizations.values()
            if _local_term(iri, contract.namespace) is not None
        },
    }
    actual_by_node: dict[NodeType, set[str]] = defaultdict(set)
    for mapping in _state_property_mappings(contract):
        if isinstance(mapping.node_type, NodeType):
            actual_by_node[mapping.node_type].update(mapping.state_terms)
    for node_type, expected_terms in expected_by_node.items():
        if actual_by_node[node_type] != expected_terms:
            _issue(
                issues,
                "state_property_coverage_mismatch",
                node_type.value,
                (
                    "State property terms do not match normalized values: "
                    f"expected {', '.join(sorted(expected_terms))}; "
                    f"got {', '.join(sorted(actual_by_node[node_type]))}."
                ),
            )


def _validate_derived_rules(
    graph: Graph,
    contract: SemanticContract,
    issues: list[SemanticValidationIssue],
) -> None:
    expected_states = set(PlanFulfillmentState)
    actual_states = set(contract.plan_fulfillment_state_normalizations)
    for state in sorted(expected_states - actual_states, key=lambda item: item.value):
        _issue(
            issues,
            "missing_derived_state_normalization",
            state.value,
            "PlanFulfillmentState value has no ontology normalization.",
        )
    for state, iri in contract.plan_fulfillment_state_normalizations.items():
        if not isinstance(state, PlanFulfillmentState):
            _issue(
                issues,
                "unknown_derived_state_normalization",
                str(state),
                "Normalization key is not a PlanFulfillmentState member.",
            )
            continue
        term = _local_term(iri, contract.namespace)
        mapping = contract.derived_state_mappings.get(term or "")
        if term is None:
            _issue(
                issues,
                "invalid_derived_state_iri",
                state.value,
                f"{iri!r} is not a local ontology IRI.",
            )
        elif mapping is None:
            _issue(
                issues,
                "derived_normalization_without_mapping",
                term,
                "Normalized fulfillment state has no DerivedStateMapping.",
            )
        elif mapping.runtime_value is not state:
            _issue(
                issues,
                "derived_state_value_mismatch",
                term,
                (
                    f"Mapping stores {mapping.runtime_value.value!r}; "
                    f"normalization requires {state.value!r}."
                ),
            )

    normalized_terms = {
        term
        for iri in contract.plan_fulfillment_state_normalizations.values()
        if (term := _local_term(iri, contract.namespace)) is not None
    }
    for term in sorted(set(contract.derived_state_mappings) - normalized_terms):
        _issue(
            issues,
            "derived_mapping_without_normalization",
            term,
            "DerivedStateMapping is not reachable from a normalized value.",
        )

    rule_names = set(contract.derived_relationship_rules)
    for key, rule in sorted(contract.derived_relationship_rules.items()):
        if key != rule.name:
            _issue(
                issues,
                "derived_rule_key_mismatch",
                key,
                f"Rule declares name {rule.name}.",
            )
        if not isinstance(rule.from_node_type, NodeType) or not isinstance(
            rule.to_node_type, NodeType
        ):
            _issue(
                issues,
                "invalid_derived_rule_endpoint",
                rule.name,
                "Derived relationship endpoints must be NodeType members.",
            )
            continue

        rule_iri = URIRef(rule.iri)
        parent_iri = URIRef(ontology_term_iri(rule.subproperty_of))
        inverse_iri = URIRef(ontology_term_iri(rule.inverse_local_term))
        if (rule_iri, RDFS.subPropertyOf, parent_iri) not in graph:
            _issue(
                issues,
                "derived_rule_subproperty_mismatch",
                rule.local_term,
                f"Ontology does not declare subproperty {rule.subproperty_of}.",
            )
        if (rule_iri, OWL.inverseOf, inverse_iri) not in graph or (
            inverse_iri,
            OWL.inverseOf,
            rule_iri,
        ) not in graph:
            _issue(
                issues,
                "derived_rule_inverse_mismatch",
                rule.local_term,
                (
                    "Ontology does not declare a symmetric inverse with "
                    f"{rule.inverse_local_term}."
                ),
            )

        _validate_derived_property_endpoint(
            graph,
            contract,
            rule.local_term,
            rule.from_node_type,
            RDFS.domain,
            "domain",
            issues,
        )
        _validate_derived_property_endpoint(
            graph,
            contract,
            rule.local_term,
            rule.to_node_type,
            RDFS.range,
            "range",
            issues,
        )
        _validate_derived_property_endpoint(
            graph,
            contract,
            rule.inverse_local_term,
            rule.to_node_type,
            RDFS.domain,
            "domain",
            issues,
        )
        _validate_derived_property_endpoint(
            graph,
            contract,
            rule.inverse_local_term,
            rule.from_node_type,
            RDFS.range,
            "range",
            issues,
        )

        for identity in rule.required_edges:
            if identity not in contract.edge_mappings_by_identity:
                _issue(
                    issues,
                    "derived_rule_unmapped_edge",
                    rule.name,
                    (
                        "Required edge has no endpoint-qualified mapping: "
                        f"{_edge_identity_label(identity)}."
                    ),
                )
        expected_edges = {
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
        }
        if set(rule.required_edges) != expected_edges:
            _issue(
                issues,
                "derived_rule_edge_requirements_mismatch",
                rule.name,
                "Completion requires SATISFIES_PLAN, TARGETS, and PRINTED_AS evidence.",
            )
        if len(rule.required_metadata) != 1 or (
            rule.required_metadata[0].node_type is not NodeType.print_
            or rule.required_metadata[0].metadata_path != "meta.result"
            or rule.required_metadata[0].expected_value != PrintResult.success.value
        ):
            _issue(
                issues,
                "derived_rule_metadata_requirements_mismatch",
                rule.name,
                "Completion requires Print.meta.result == 'success'.",
            )

    for mapping in contract.derived_state_mappings.values():
        if mapping.rule_name not in rule_names:
            _issue(
                issues,
                "derived_state_unknown_rule",
                mapping.local_term,
                f"Unknown rule {mapping.rule_name!r}.",
            )

    for mapping in _derived_state_property_mappings(contract):
        if mapping.rule_name not in rule_names:
            _issue(
                issues,
                "derived_state_property_unknown_rule",
                mapping.local_term,
                f"Unknown rule {mapping.rule_name!r}.",
            )
        expected_terms = set(contract.derived_state_mappings)
        if set(mapping.state_terms) != expected_terms:
            _issue(
                issues,
                "derived_state_property_coverage_mismatch",
                mapping.local_term,
                (
                    f"Expected {', '.join(sorted(expected_terms))}; "
                    f"got {', '.join(sorted(mapping.state_terms))}."
                ),
            )
        _validate_derived_property_endpoint(
            graph,
            contract,
            mapping.local_term,
            mapping.node_type,
            RDFS.domain,
            "domain",
            issues,
        )
        range_iri = URIRef(ontology_term_iri("PlanFulfillmentState"))
        if (URIRef(mapping.iri), RDFS.range, range_iri) not in graph:
            _issue(
                issues,
                "derived_state_property_range_mismatch",
                mapping.local_term,
                "Ontology range must be PlanFulfillmentState.",
            )


def _validate_derived_property_endpoint(
    graph: Graph,
    contract: SemanticContract,
    local_term: str,
    node_type: NodeType,
    predicate: URIRef,
    endpoint_name: str,
    issues: list[SemanticValidationIssue],
) -> None:
    class_mapping = next(
        (
            mapping
            for mapping in contract.class_mappings.values()
            if mapping.node_type is node_type
        ),
        None,
    )
    if class_mapping is None:
        return
    constraints = tuple(graph.objects(URIRef(ontology_term_iri(local_term)), predicate))
    endpoint_class = URIRef(class_mapping.iri)
    if not constraints:
        _issue(
            issues,
            f"derived_property_{endpoint_name}_mismatch",
            local_term,
            f"Ontology does not declare a required {endpoint_name}.",
        )
    elif all(
        not any(
            _is_subclass_or_same(graph, endpoint_class, alternative)
            for alternative in _class_constraint_alternatives(graph, constraint)
        )
        for constraint in constraints
    ):
        _issue(
            issues,
            f"derived_property_{endpoint_name}_mismatch",
            local_term,
            (
                f"Ontology {endpoint_name} is incompatible with "
                f"{class_mapping.local_term}."
            ),
        )


def _validate_normalization_values(
    graph: Graph,
    contract: SemanticContract,
    normalizations: Mapping[Enum, str],
    enum_type: type[Enum],
    storage_path: str,
    issues: list[SemanticValidationIssue],
) -> None:
    actual_values = set(normalizations)
    expected_values = set(enum_type)
    for value in sorted(expected_values - actual_values, key=lambda item: item.value):
        _issue(
            issues,
            "missing_normalized_value",
            f"{storage_path}={value.value}",
            "A runtime enum value is not normalized to an ontology state.",
        )
    for value in sorted(actual_values - expected_values, key=lambda item: str(item)):
        _issue(
            issues,
            "unknown_normalized_value",
            f"{storage_path}={value}",
            "The normalization key is not a supported runtime enum value.",
        )

    for value, iri in normalizations.items():
        if not isinstance(value, enum_type):
            continue
        term = _local_term(iri, contract.namespace)
        if term is None:
            _issue(
                issues,
                "invalid_normalized_state_iri",
                f"{storage_path}={value}",
                f"{iri!r} is not a local ontology IRI.",
            )
            continue
        state_mapping = contract.state_mappings.get(term)
        if state_mapping is None:
            _issue(
                issues,
                "normalization_without_state_mapping",
                term,
                f"{storage_path} value {value.value!r} has no StateMapping.",
            )
            continue
        if state_mapping.runtime_value != value.value:
            _issue(
                issues,
                "normalized_value_mismatch",
                term,
                (
                    f"StateMapping stores {state_mapping.runtime_value!r}; "
                    f"normalization requires {value.value!r}."
                ),
            )
        if state_mapping.storage_path != storage_path:
            _issue(
                issues,
                "normalized_storage_path_mismatch",
                term,
                (
                    f"StateMapping stores {state_mapping.storage_path}; "
                    f"normalization requires {storage_path}."
                ),
            )
        if "state" not in _term_kinds(graph, URIRef(iri)):
            _issue(
                issues,
                "normalized_state_iri_kind_mismatch",
                term,
                "Normalized IRI is not declared as a State individual.",
            )


def _validate_metadata_path(
    term: str,
    node_type: NodeType,
    path: str,
    issues: list[SemanticValidationIssue],
) -> None:
    if not path.startswith("meta.") or path.count(".") != 1:
        _issue(
            issues,
            "invalid_metadata_path",
            term,
            f"{path!r} must be a direct meta.<field> path.",
        )
        return
    _validate_model_field(term, node_type, path.removeprefix("meta."), issues)


def _validate_qualified_metadata_path(
    term: str, path: str, issues: list[SemanticValidationIssue]
) -> None:
    node_type_name, separator, metadata_path = path.partition(".")
    node_type = _node_type_for_value(node_type_name)
    if not separator or node_type is None:
        _issue(
            issues,
            "invalid_qualified_metadata_path",
            term,
            f"{path!r} must begin with a runtime NodeType value.",
        )
        return
    _validate_metadata_path(term, node_type, metadata_path, issues)


def _validate_model_field(
    term: str, node_type: NodeType, field: str, issues: list[SemanticValidationIssue]
) -> None:
    schema = NODE_META_SCHEMAS.get(node_type)
    if schema is None:
        _issue(
            issues,
            "missing_metadata_schema",
            term,
            f"{node_type.value} has no Pydantic metadata schema.",
        )
        return
    if not issubclass(schema, BaseModel) or field not in schema.model_fields:
        _issue(
            issues,
            "unknown_metadata_field",
            term,
            f"{node_type.value}.meta.{field} is not a Pydantic model field.",
        )


def _validate_edge_property_path(
    term: str,
    path: str,
    contract: SemanticContract,
    issues: list[SemanticValidationIssue],
) -> None:
    prefix, separator, property_name = path.partition("].props.")
    if not separator or not prefix.startswith("edge[") or not property_name:
        _issue(
            issues,
            "invalid_edge_property_path",
            term,
            f"{path!r} must use edge[EDGE_TYPE].props.<field>.",
        )
        return
    edge_type_value = prefix.removeprefix("edge[")
    try:
        edge_type = EdgeType(edge_type_value)
    except ValueError:
        _issue(
            issues,
            "invalid_edge_property_type",
            term,
            f"{edge_type_value!r} is not an EdgeType value.",
        )
        return
    if "props" not in Edge.model_fields:
        _issue(
            issues,
            "missing_edge_properties_field",
            term,
            "Edge model no longer exposes props.",
        )
    if not property_name.isidentifier():
        _issue(
            issues,
            "invalid_edge_property_name",
            term,
            f"{property_name!r} is not a valid property name.",
        )
    if not any(
        mapping.identity.edge_type is edge_type
        for mapping in _object_mappings(contract)
    ):
        _issue(
            issues,
            "unmapped_edge_property_type",
            term,
            f"{edge_type.value} has no endpoint-qualified object-property mapping.",
        )


def _declared_local_terms(graph: Graph, namespace: str) -> dict[str, set[str]]:
    terms: dict[str, set[str]] = {}
    for subject in set(graph.subjects()):
        if not isinstance(subject, URIRef):
            continue
        local_term = _local_term(str(subject), namespace)
        if local_term is None:
            continue
        kinds = _term_kinds(graph, subject)
        if kinds:
            terms[local_term] = kinds
    return terms


def _term_kinds(graph: Graph, iri: URIRef) -> set[str]:
    kinds = {
        kind
        for kind, rdf_type in _RDF_KIND_TYPES.items()
        if (iri, RDF.type, rdf_type) in graph
    }
    state_iri = URIRef(ontology_term_iri("State"))
    if any(
        isinstance(rdf_type, URIRef)
        and _is_subclass_or_same(graph, rdf_type, state_iri)
        for rdf_type in graph.objects(iri, RDF.type)
    ):
        kinds.add("state")
    return kinds


def _object_mappings(contract: SemanticContract) -> tuple[ObjectPropertyMapping, ...]:
    return tuple(
        mapping
        for mappings in contract.object_property_mappings.values()
        for mapping in mappings
    )


def _state_property_mappings(
    contract: SemanticContract,
) -> tuple[StatePropertyMapping, ...]:
    return tuple(
        mapping
        for mappings in contract.state_property_mappings.values()
        for mapping in mappings
    )


def _derived_state_property_mappings(
    contract: SemanticContract,
) -> tuple[DerivedStatePropertyMapping, ...]:
    return tuple(
        mapping
        for mappings in contract.derived_state_property_mappings.values()
        for mapping in mappings
    )


def _normalization_context(
    normalizations: Mapping[Enum, str], enum_type: type[Enum]
) -> str:
    return ", ".join(
        f"{value.value}→{iri.rsplit('#', maxsplit=1)[-1]}"
        for value, iri in sorted(normalizations.items(), key=lambda item: item[0].value)
        if isinstance(value, enum_type)
    )


def _local_term(iri: str, namespace: str) -> str | None:
    if not iri.startswith(namespace):
        return None
    local_term = iri.removeprefix(namespace)
    return local_term or None


def _node_type_for_value(value: str) -> NodeType | None:
    try:
        return NodeType(value)
    except ValueError:
        return None


def _edge_identity_label(identity: EdgeIdentity) -> str:
    return (
        f"{identity.edge_type.value} "
        f"({identity.from_node_type.value}->{identity.to_node_type.value})"
    )


def _issue(
    issues: list[SemanticValidationIssue], code: str, term: str, detail: str
) -> None:
    issues.append(SemanticValidationIssue(code, term, detail))


__all__ = [
    "DEFAULT_SEMANTIC_CONTRACT",
    "SemanticContract",
    "SemanticValidationError",
    "SemanticValidationIssue",
    "generate_semantic_context",
    "validate_and_generate_semantic_context",
    "validate_semantic_contract",
]
