"""Tests for the canonical packaged ontology resource."""

from __future__ import annotations

import pytest
from rdflib import Graph, Literal, URIRef
from rdflib.namespace import OWL, RDF, RDFS

from lineage import ontology_resources
from lineage.ontology_resources import (
    OntologyResourceError,
    load_ontology,
    ontology_resource,
    parse_ontology_turtle,
    read_ontology_turtle,
    validate_ontology_graph,
)
from lineage.semantic_contract import ONTOLOGY_IRI, ONTOLOGY_VERSION


def test_canonical_turtle_is_present_in_package_data():
    resource = ontology_resource()

    assert resource.is_file()
    assert resource.name == "printing-process.ttl"
    assert read_ontology_turtle().startswith("@prefix :")


def test_packaged_ontology_parses_with_pinned_iri_and_version():
    graph = load_ontology()

    assert (None, RDF.type, OWL.Ontology) in graph
    assert (
        None,
        OWL.versionInfo,
        None,
    ) in graph
    assert (
        URIRef(ONTOLOGY_IRI),
        OWL.versionInfo,
        Literal(ONTOLOGY_VERSION),
    ) in graph


def test_plan_fulfillment_terms_have_canonical_rdf_shapes():
    graph = load_ontology()

    def term(local: str) -> URIRef:
        return URIRef(f"{ONTOLOGY_IRI}#{local}")

    assert (term("PlanFulfillmentState"), RDF.type, OWL.Class) in graph
    assert (
        term("PlanFulfillmentState"),
        RDFS.subClassOf,
        term("State"),
    ) in graph
    for state in ("Unstarted", "Attempted", "Satisfied"):
        assert (term(state), RDF.type, term("PlanFulfillmentState")) in graph
        assert (term(state), RDF.type, OWL.NamedIndividual) in graph

    assert (
        term("hasFulfillmentState"),
        RDFS.domain,
        term("PlanArtifact"),
    ) in graph
    assert (
        term("hasFulfillmentState"),
        RDFS.range,
        term("PlanFulfillmentState"),
    ) in graph
    assert (term("completesPlan"), RDFS.domain, term("Print")) in graph
    assert (term("completesPlan"), RDFS.range, term("PlannedBoard")) in graph
    assert (
        term("completesPlan"),
        RDFS.subPropertyOf,
        term("satisfiesPlan"),
    ) in graph
    assert (term("completesPlan"), OWL.inverseOf, term("completedBy")) in graph
    assert (term("completedBy"), OWL.inverseOf, term("completesPlan")) in graph
    assert (term("completedBy"), RDFS.domain, term("PlannedBoard")) in graph
    assert (term("completedBy"), RDFS.range, term("Print")) in graph
    satisfies_label = str(graph.value(term("satisfiesPlan"), RDFS.label))
    satisfies_comment = str(graph.value(term("satisfiesPlan"), RDFS.comment))
    assert satisfies_label == "attempts plan"
    assert "does not prove successful plan fulfillment" in satisfies_comment


def test_invalid_turtle_has_deterministic_error():
    with pytest.raises(
        OntologyResourceError,
        match=r"^Packaged ontology Turtle is invalid\.$",
    ):
        parse_ontology_turtle("not valid turtle {")


def test_unavailable_resource_has_deterministic_error(monkeypatch):
    class UnavailableResource:
        def read_text(self, *, encoding: str) -> str:
            raise FileNotFoundError(encoding)

    monkeypatch.setattr(
        ontology_resources,
        "ontology_resource",
        lambda: UnavailableResource(),
    )

    with pytest.raises(
        OntologyResourceError,
        match=r"^Packaged ontology resource is unavailable\.$",
    ):
        read_ontology_turtle()


def test_unexpected_ontology_iri_has_deterministic_error():
    graph = Graph().parse(
        data=(
            "@prefix owl: <http://www.w3.org/2002/07/owl#> .\n"
            "<https://example.test/ontology> a owl:Ontology ;\n"
            f'  owl:versionInfo "{ONTOLOGY_VERSION}" .\n'
        ),
        format="turtle",
    )

    with pytest.raises(
        OntologyResourceError,
        match=rf"^Ontology IRI does not match expected value: {ONTOLOGY_IRI}\.$",
    ):
        validate_ontology_graph(graph)


def test_unexpected_ontology_version_has_deterministic_error():
    graph = Graph().parse(
        data=(
            "@prefix owl: <http://www.w3.org/2002/07/owl#> .\n"
            f"<{ONTOLOGY_IRI}> a owl:Ontology ;\n"
            '  owl:versionInfo "0.3.0" .\n'
        ),
        format="turtle",
    )

    with pytest.raises(
        OntologyResourceError,
        match=rf"^Ontology version does not match expected value: {ONTOLOGY_VERSION}\.$",
    ):
        validate_ontology_graph(graph)
