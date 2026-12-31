"""Deterministic, mapping-only explanations for ontology-aware agent tools."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable
from typing import Literal

from pydantic import BaseModel, Field

from .semantic_contract import (
    CLASS_MAPPINGS,
    DATATYPE_PROPERTY_MAPPINGS,
    LOCAL_TERM_LEDGER,
    OBJECT_PROPERTY_MAPPINGS,
    STATE_MAPPINGS,
    STATE_PROPERTY_MAPPINGS,
    ClassMapping,
    DatatypePropertyMapping,
    EvidenceKind,
    LedgerStatus,
    ObjectPropertyMapping,
    OntologyTermKind,
    SemanticEvidence,
    SemanticQueryCapability,
    StateMapping,
    StatePropertyMapping,
    TermLedgerEntry,
)


class SemanticExplanationError(ValueError):
    """Base error for deterministic semantic explanation rejections."""


class UnknownSemanticTermError(SemanticExplanationError):
    """Raised when an exact local ontology term is not in the ledger."""


class SupportLimitUnavailableError(SemanticExplanationError):
    """Raised when a support-limit explanation is requested for a mapped term."""


class RelationshipEndpointError(SemanticExplanationError):
    """Raised when a relationship endpoint is not a mapped runtime class."""


class RuntimeStorageMapping(BaseModel):
    """One application-schema location represented by an ontology term."""

    kind: Literal["node", "edge", "field", "state"]
    node_type: str | None = None
    edge_type: str | None = None
    from_node_type: str | None = None
    to_node_type: str | None = None
    storage_paths: tuple[str, ...] = ()
    cardinality: str | None = None


class ConceptRelationship(BaseModel):
    """One capability-approved relationship adjacent to a described concept."""

    storage_direction: Literal["incoming", "outgoing"]
    from_local_term: str
    to_local_term: str
    local_term: str
    label: str
    description: str
    ontology_iri: str
    classification: str
    traversed_by_lineage: bool
    cardinality: str
    runtime_storage: RuntimeStorageMapping
    evidence: tuple[SemanticEvidence, ...]


class ConceptDescription(BaseModel):
    """A mapping-only description of an ontology class, property, or state."""

    local_term: str
    term_kind: OntologyTermKind
    ledger_status: LedgerStatus
    label: str
    description: str
    ontology_iri: str
    runtime_storage: tuple[RuntimeStorageMapping, ...] = ()
    relationships: tuple[ConceptRelationship, ...] = ()
    evidence: list[SemanticEvidence] = Field(default_factory=list)


class RelationshipPathSegment(BaseModel):
    """One directed, endpoint-qualified ontology object-property mapping."""

    from_local_term: str
    to_local_term: str
    local_term: str
    label: str
    description: str
    ontology_iri: str
    edge_type: str
    classification: str
    traversed_by_lineage: bool
    cardinality: str
    runtime_storage: RuntimeStorageMapping


class RelationshipPathExplanation(BaseModel):
    """The deterministic directed path between two mapped runtime classes."""

    from_local_term: str
    to_local_term: str
    found: bool
    message: str
    segments: tuple[RelationshipPathSegment, ...] = ()
    evidence: list[SemanticEvidence] = Field(default_factory=list)


class SupportLimitExplanation(BaseModel):
    """A capability boundary for an intentionally future or unsupported term."""

    local_term: str
    term_kind: OntologyTermKind
    ledger_status: LedgerStatus
    label: str
    ontology_iri: str
    limitation: str
    evidence: list[SemanticEvidence] = Field(default_factory=list)


_CLASS_TERM_BY_NODE_TYPE = {
    mapping.node_type: local_term for local_term, mapping in CLASS_MAPPINGS.items()
}


def describe_concept(local_term: str) -> ConceptDescription:
    """Describe one exact local term using only reviewed mapping declarations."""
    entry = _ledger_entry(local_term)
    label, description, runtime_storage = _concept_details(entry)
    relationships = _concept_relationships(entry.local_term)
    evidence = [
        SemanticEvidence(
            kind=EvidenceKind.ontology,
            label=f"{entry.kind.value.replace('_', ' ')}: {label}",
            ontology_iri=entry.iri,
        )
    ]
    evidence.extend(
        SemanticEvidence(
            kind=EvidenceKind.application_schema,
            label=_storage_evidence_label(storage),
            ontology_iri=entry.iri,
        )
        for storage in runtime_storage
    )
    evidence.extend(
        evidence for relationship in relationships for evidence in relationship.evidence
    )
    return ConceptDescription(
        local_term=entry.local_term,
        term_kind=entry.kind,
        ledger_status=entry.status,
        label=label,
        description=description,
        ontology_iri=entry.iri,
        runtime_storage=runtime_storage,
        relationships=relationships,
        evidence=evidence,
    )


def explain_relationship_path(
    from_local_term: str, to_local_term: str
) -> RelationshipPathExplanation:
    """Return a deterministic directed object-property path without data access."""
    _mapped_class_endpoint(from_local_term)
    _mapped_class_endpoint(to_local_term)

    mappings = _find_path(from_local_term, to_local_term)
    if mappings is None:
        return RelationshipPathExplanation(
            from_local_term=from_local_term,
            to_local_term=to_local_term,
            found=False,
            message=(
                f"No directed mapped relationship path exists from "
                f"{from_local_term} to {to_local_term}."
            ),
        )

    segments = tuple(_path_segment(mapping) for mapping in mappings)
    evidence = [
        evidence
        for segment in segments
        for evidence in (
            SemanticEvidence(
                kind=EvidenceKind.ontology,
                label=(
                    f"{segment.from_local_term} --{segment.label}--> "
                    f"{segment.to_local_term}"
                ),
                ontology_iri=segment.ontology_iri,
            ),
            SemanticEvidence(
                kind=EvidenceKind.application_schema,
                label=(
                    f"{segment.classification} relationship; "
                    f"lineage traversal is "
                    f"{'enabled' if segment.traversed_by_lineage else 'not enabled'}."
                ),
                ontology_iri=segment.ontology_iri,
            ),
        )
    ]
    message = (
        f"{from_local_term} is the same mapped concept as {to_local_term}."
        if not segments
        else f"Found {len(segments)} directed mapped relationship segment(s)."
    )
    return RelationshipPathExplanation(
        from_local_term=from_local_term,
        to_local_term=to_local_term,
        found=True,
        message=message,
        segments=segments,
        evidence=evidence,
    )


def explain_support_limit(local_term: str) -> SupportLimitExplanation:
    """Explain a ledgered capability limit without inspecting instance data."""
    entry = _ledger_entry(local_term)
    if entry.status is LedgerStatus.mapped:
        raise SupportLimitUnavailableError(
            f"Support-limit explanation is unavailable for mapped term: "
            f"{entry.local_term}."
        )

    label = _humanize_term(entry.local_term)
    limitation = (
        f"{entry.rationale} No corresponding application data is recorded "
        "by this release."
    )
    return SupportLimitExplanation(
        local_term=entry.local_term,
        term_kind=entry.kind,
        ledger_status=entry.status,
        label=label,
        ontology_iri=entry.iri,
        limitation=limitation,
        evidence=[
            SemanticEvidence(
                kind=EvidenceKind.capability_limit,
                label=f"{label}: {entry.status.value.replace('_', ' ')}.",
                ontology_iri=entry.iri,
            )
        ],
    )


def _ledger_entry(local_term: str) -> TermLedgerEntry:
    entry = LOCAL_TERM_LEDGER.get(local_term)
    if entry is None:
        raise UnknownSemanticTermError(f"Unknown ontology term: {local_term}.")
    return entry


def _concept_details(
    entry: TermLedgerEntry,
) -> tuple[str, str, tuple[RuntimeStorageMapping, ...]]:
    class_mapping = CLASS_MAPPINGS.get(entry.local_term)
    if class_mapping is not None:
        return _class_details(class_mapping)

    object_mappings = OBJECT_PROPERTY_MAPPINGS.get(entry.local_term)
    if object_mappings is not None:
        return _object_property_details(object_mappings)

    datatype_mapping = DATATYPE_PROPERTY_MAPPINGS.get(entry.local_term)
    if datatype_mapping is not None:
        return _datatype_property_details(datatype_mapping)

    state_mapping = STATE_MAPPINGS.get(entry.local_term)
    if state_mapping is not None:
        return _state_details(state_mapping)

    state_property_mappings = STATE_PROPERTY_MAPPINGS.get(entry.local_term)
    if state_property_mappings is not None:
        return _state_property_details(state_property_mappings)

    if entry.local_term == "State":
        return _state_vocabulary_details()

    return (
        _humanize_term(entry.local_term),
        entry.rationale,
        (),
    )


def _class_details(
    mapping: ClassMapping,
) -> tuple[str, str, tuple[RuntimeStorageMapping, ...]]:
    return (
        mapping.label,
        mapping.description,
        (
            RuntimeStorageMapping(
                kind="node",
                node_type=mapping.node_type.value,
                storage_paths=mapping.metadata_paths,
            ),
        ),
    )


def _object_property_details(
    mappings: tuple[ObjectPropertyMapping, ...],
) -> tuple[str, str, tuple[RuntimeStorageMapping, ...]]:
    first = mappings[0]
    storage = tuple(_edge_storage(mapping) for mapping in mappings)
    descriptions = tuple(dict.fromkeys(mapping.description for mapping in mappings))
    return first.label, " ".join(descriptions), storage


def _datatype_property_details(
    mapping: DatatypePropertyMapping,
) -> tuple[str, str, tuple[RuntimeStorageMapping, ...]]:
    return (
        mapping.label,
        mapping.description,
        (RuntimeStorageMapping(kind="field", storage_paths=mapping.storage_paths),),
    )


def _state_details(
    mapping: StateMapping,
) -> tuple[str, str, tuple[RuntimeStorageMapping, ...]]:
    return (
        mapping.label,
        f"Normalized runtime value {mapping.runtime_value!r}.",
        (
            RuntimeStorageMapping(
                kind="state",
                storage_paths=(mapping.storage_path,),
            ),
        ),
    )


def _state_property_details(
    mappings: tuple[StatePropertyMapping, ...],
) -> tuple[str, str, tuple[RuntimeStorageMapping, ...]]:
    return (
        mappings[0].label,
        "Connects supported project or print values to their normalized states.",
        tuple(
            RuntimeStorageMapping(
                kind="state",
                node_type=mapping.node_type.value,
                storage_paths=(mapping.storage_path,),
            )
            for mapping in mappings
        ),
    )


def _state_vocabulary_details() -> tuple[str, str, tuple[RuntimeStorageMapping, ...]]:
    storage = tuple(
        RuntimeStorageMapping(
            kind="state",
            storage_paths=(mapping.storage_path,),
        )
        for mapping in STATE_MAPPINGS.values()
    )
    return (
        "State",
        "Normalized vocabulary for supported project-status and print-result values.",
        storage,
    )


def _concept_relationships(local_term: str) -> tuple[ConceptRelationship, ...]:
    relationships = []
    for mappings in OBJECT_PROPERTY_MAPPINGS.values():
        for mapping in mappings:
            if (
                SemanticQueryCapability.describe_concept
                not in mapping.approved_handlers
            ):
                continue

            from_local_term = _CLASS_TERM_BY_NODE_TYPE[mapping.identity.from_node_type]
            to_local_term = _CLASS_TERM_BY_NODE_TYPE[mapping.identity.to_node_type]
            if local_term == from_local_term:
                storage_direction = "outgoing"
            elif local_term == to_local_term:
                storage_direction = "incoming"
            else:
                continue

            storage = _edge_storage(mapping)
            relationships.append(
                ConceptRelationship(
                    storage_direction=storage_direction,
                    from_local_term=from_local_term,
                    to_local_term=to_local_term,
                    local_term=mapping.local_term,
                    label=mapping.label,
                    description=mapping.description,
                    ontology_iri=mapping.iri,
                    classification=mapping.classification.value,
                    traversed_by_lineage=mapping.traversed_by_lineage,
                    cardinality=mapping.cardinality,
                    runtime_storage=storage,
                    evidence=(
                        SemanticEvidence(
                            kind=EvidenceKind.ontology,
                            label=(
                                f"{storage_direction.title()} relationship: "
                                f"{from_local_term} --{mapping.label}--> "
                                f"{to_local_term}."
                            ),
                            ontology_iri=mapping.iri,
                        ),
                        SemanticEvidence(
                            kind=EvidenceKind.application_schema,
                            label=(
                                f"Runtime edge {storage.edge_type}: "
                                f"{storage.from_node_type} to "
                                f"{storage.to_node_type}; "
                                f"{storage_direction} for {local_term}."
                            ),
                            ontology_iri=mapping.iri,
                        ),
                    ),
                )
            )

    return tuple(
        sorted(
            relationships,
            key=lambda relationship: (
                relationship.storage_direction,
                relationship.local_term,
                relationship.from_local_term,
                relationship.to_local_term,
            ),
        )
    )


def _mapped_class_endpoint(local_term: str) -> ClassMapping:
    entry = _ledger_entry(local_term)
    mapping = CLASS_MAPPINGS.get(local_term)
    if entry.kind is not OntologyTermKind.class_ or mapping is None:
        raise RelationshipEndpointError(
            f"Relationship paths require a mapped runtime class term: {local_term}."
        )
    return mapping


def _find_path(
    from_local_term: str, to_local_term: str
) -> tuple[ObjectPropertyMapping, ...] | None:
    if from_local_term == to_local_term:
        return ()

    queue: deque[tuple[str, tuple[ObjectPropertyMapping, ...]]] = deque(
        [(from_local_term, ())]
    )
    visited = {from_local_term}
    while queue:
        current, current_path = queue.popleft()
        for mapping in _outgoing_mappings(current):
            next_term = _CLASS_TERM_BY_NODE_TYPE[mapping.identity.to_node_type]
            path = (*current_path, mapping)
            if next_term == to_local_term:
                return path
            if next_term not in visited:
                visited.add(next_term)
                queue.append((next_term, path))
    return None


def _outgoing_mappings(local_term: str) -> Iterable[ObjectPropertyMapping]:
    return tuple(
        sorted(
            (
                mapping
                for mappings in OBJECT_PROPERTY_MAPPINGS.values()
                for mapping in mappings
                if SemanticQueryCapability.explain_relationship_path
                in mapping.approved_handlers
                if _CLASS_TERM_BY_NODE_TYPE[mapping.identity.from_node_type]
                == local_term
            ),
            key=lambda mapping: (
                mapping.local_term,
                _CLASS_TERM_BY_NODE_TYPE[mapping.identity.to_node_type],
                mapping.identity.edge_type.value,
            ),
        )
    )


def _path_segment(mapping: ObjectPropertyMapping) -> RelationshipPathSegment:
    return RelationshipPathSegment(
        from_local_term=_CLASS_TERM_BY_NODE_TYPE[mapping.identity.from_node_type],
        to_local_term=_CLASS_TERM_BY_NODE_TYPE[mapping.identity.to_node_type],
        local_term=mapping.local_term,
        label=mapping.label,
        description=mapping.description,
        ontology_iri=mapping.iri,
        edge_type=mapping.identity.edge_type.value,
        classification=mapping.classification.value,
        traversed_by_lineage=mapping.traversed_by_lineage,
        cardinality=mapping.cardinality,
        runtime_storage=_edge_storage(mapping),
    )


def _edge_storage(mapping: ObjectPropertyMapping) -> RuntimeStorageMapping:
    return RuntimeStorageMapping(
        kind="edge",
        edge_type=mapping.identity.edge_type.value,
        from_node_type=mapping.identity.from_node_type.value,
        to_node_type=mapping.identity.to_node_type.value,
        cardinality=mapping.cardinality,
    )


def _storage_evidence_label(storage: RuntimeStorageMapping) -> str:
    if storage.kind == "node":
        fields = ", ".join(storage.storage_paths)
        return f"Runtime node type {storage.node_type}; fields: {fields}."
    if storage.kind == "edge":
        return (
            f"Runtime edge {storage.edge_type}: {storage.from_node_type} to "
            f"{storage.to_node_type}."
        )
    return f"Runtime storage: {', '.join(storage.storage_paths)}."


def _humanize_term(local_term: str) -> str:
    words: list[str] = []
    for character in local_term:
        if character.isupper() and words:
            words.append(" ")
        words.append(character)
    return "".join(words)
