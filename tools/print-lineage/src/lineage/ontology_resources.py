"""Load and validate the canonical packaged printing-process ontology."""

from __future__ import annotations

from importlib import resources
from importlib.resources.abc import Traversable

from rdflib import Graph, Literal, URIRef
from rdflib.exceptions import ParserError
from rdflib.namespace import OWL, RDF
from rdflib.plugins.parsers.notation3 import BadSyntax

from .semantic_contract import (
    CANONICAL_ONTOLOGY_RESOURCE_PATH,
    ONTOLOGY_IRI,
    ONTOLOGY_RESOURCE_OWNER,
    ONTOLOGY_VERSION,
)

_ONTOLOGY_RESOURCE_NAME = CANONICAL_ONTOLOGY_RESOURCE_PATH.rsplit("/", maxsplit=1)[-1]
_EXPECTED_ONTOLOGY_IRI = URIRef(ONTOLOGY_IRI)
_EXPECTED_ONTOLOGY_VERSION = Literal(ONTOLOGY_VERSION)


class OntologyResourceError(RuntimeError):
    """Raised when the packaged ontology cannot be loaded or validated."""


def ontology_resource() -> Traversable:
    """Return the canonical Turtle resource bundled with the application."""
    return resources.files(ONTOLOGY_RESOURCE_OWNER).joinpath(_ONTOLOGY_RESOURCE_NAME)


def read_ontology_turtle() -> str:
    """Read the canonical Turtle document from package data."""
    try:
        return ontology_resource().read_text(encoding="utf-8")
    except (
        FileNotFoundError,
        ModuleNotFoundError,
        OSError,
        UnicodeDecodeError,
    ) as error:
        raise OntologyResourceError(
            "Packaged ontology resource is unavailable."
        ) from error


def parse_ontology_turtle(turtle: str) -> Graph:
    """Parse Turtle text into an RDF graph without executing a query."""
    try:
        return Graph().parse(data=turtle, format="turtle", publicID=ONTOLOGY_IRI)
    except (BadSyntax, ParserError, UnicodeDecodeError) as error:
        raise OntologyResourceError("Packaged ontology Turtle is invalid.") from error


def validate_ontology_graph(graph: Graph) -> None:
    """Validate the ontology's mapping-owned IRI and version pins."""
    if (_EXPECTED_ONTOLOGY_IRI, RDF.type, OWL.Ontology) not in graph:
        raise OntologyResourceError(
            f"Ontology IRI does not match expected value: {ONTOLOGY_IRI}."
        )

    versions = set(graph.objects(_EXPECTED_ONTOLOGY_IRI, OWL.versionInfo))
    if versions != {_EXPECTED_ONTOLOGY_VERSION}:
        raise OntologyResourceError(
            f"Ontology version does not match expected value: {ONTOLOGY_VERSION}."
        )


def load_ontology() -> Graph:
    """Load, parse, and validate the canonical packaged ontology."""
    graph = parse_ontology_turtle(read_ontology_turtle())
    validate_ontology_graph(graph)
    return graph


__all__ = [
    "OntologyResourceError",
    "load_ontology",
    "ontology_resource",
    "parse_ontology_turtle",
    "read_ontology_turtle",
    "validate_ontology_graph",
]
