#!/usr/bin/env python3
"""Validate Turtle documents with RDFLib."""

from __future__ import annotations

import argparse
from pathlib import Path

from rdflib import BNode, Graph, URIRef
from rdflib.namespace import OWL, RDF, RDFS
from rdflib.plugins.parsers.notation3 import BadSyntax


STRUCTURAL_PREDICATES = (
    RDFS.subClassOf,
    RDFS.domain,
    RDFS.range,
    RDFS.subPropertyOf,
    OWL.inverseOf,
)
DECLARATION_TYPES = (OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty)


def ontology_namespaces(graph: Graph) -> set[str]:
    """Return namespace URIs that identify terms defined by this document."""
    namespaces = {
        str(namespace)
        for prefix, namespace in graph.namespaces()
        if prefix == ""
    }

    for ontology in graph.subjects(RDF.type, OWL.Ontology):
        namespace = str(ontology)
        namespaces.add(namespace if namespace.endswith(("#", "/")) else f"{namespace}#")

    return namespaces


def union_members(graph: Graph, head: BNode | URIRef) -> set[URIRef]:
    """Return URI terms contained in a possibly nested owl:unionOf list."""
    members: set[URIRef] = set()
    visited: set[BNode | URIRef] = set()
    current: BNode | URIRef = head

    while current != RDF.nil and current not in visited:
        visited.add(current)
        member = graph.value(current, RDF.first)
        if isinstance(member, URIRef):
            members.add(member)
        elif isinstance(member, BNode):
            for nested_head in graph.objects(member, OWL.unionOf):
                members.update(union_members(graph, nested_head))

        rest = graph.value(current, RDF.rest)
        if not isinstance(rest, (BNode, URIRef)):
            break
        current = rest

    return members


def referenced_terms(graph: Graph, value: BNode | URIRef) -> set[URIRef]:
    """Return namespace terms referenced directly or through owl:unionOf."""
    if isinstance(value, URIRef):
        return {value}
    if not isinstance(value, BNode):
        return set()

    terms: set[URIRef] = set()
    for union_head in graph.objects(value, OWL.unionOf):
        terms.update(union_members(graph, union_head))
    return terms


def structural_findings(graph: Graph) -> list[tuple[URIRef | BNode, URIRef, URIRef]]:
    """Find undeclared document-namespace terms used by structural axioms."""
    namespaces = ontology_namespaces(graph)
    declarations = {
        term
        for declaration_type in DECLARATION_TYPES
        for term in graph.subjects(RDF.type, declaration_type)
    }
    findings: list[tuple[URIRef | BNode, URIRef, URIRef]] = []

    for subject, predicate, value in graph.triples((None, None, None)):
        if predicate not in STRUCTURAL_PREDICATES:
            continue
        if not isinstance(subject, (BNode, URIRef)) or not isinstance(
            value, (BNode, URIRef)
        ):
            continue

        for term in referenced_terms(graph, value):
            if any(str(term).startswith(namespace) for namespace in namespaces) and (
                term not in declarations
            ):
                findings.append((subject, predicate, term))

    return findings


def validate(path: Path) -> bool:
    """Parse one Turtle document and report its outcome."""
    try:
        graph = Graph().parse(path, format="turtle")
    except (BadSyntax, OSError, UnicodeDecodeError) as error:
        print(f"INVALID {path}: {error}")
        return False

    findings = structural_findings(graph)
    for subject, predicate, term in findings:
        print(f"UNDECLARED {term} referenced by {predicate} on {subject}")
    if findings:
        print(f"INVALID {path}: structural reference validation failed")
        return False

    print(f"VALID {path}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate one or more Turtle documents with RDFLib."
    )
    parser.add_argument("paths", metavar="FILE", nargs="+", type=Path)
    arguments = parser.parse_args()

    outcomes = [validate(path) for path in arguments.paths]
    return 0 if all(outcomes) else 1


if __name__ == "__main__":
    raise SystemExit(main())
