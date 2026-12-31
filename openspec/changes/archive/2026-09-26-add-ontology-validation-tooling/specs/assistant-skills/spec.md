## ADDED Requirements

### Requirement: Ontology Validation Skill
The repository SHALL provide an `ontology-validation` skill at
`.github/skills/ontology-validation/SKILL.md`. The skill SHALL document how to
create and recreate the repository-local validation environment, install its
dependencies, and validate a specified Turtle document. The skill SHALL use
the isolated validation environment rather than application or Docker runtime
environments.

#### Scenario: Agent validates a Turtle document
- **WHEN** an agent needs to validate a Turtle document in the repository
- **THEN** it follows the skill's documented command and receives a successful
  parse result or a nonzero validation failure identifying the invalid file

#### Scenario: Validation environment is absent
- **WHEN** the validation environment does not exist on a contributor machine
- **THEN** the skill provides complete commands to install `uv`, create the
  repository-local Python 3.13 environment, and synchronize validation
  dependencies

### Requirement: Structural Reference Validation
The validator SHALL additionally report every term in the validated document's
own namespace that is referenced by a structural axiom (`rdfs:subClassOf`,
`rdfs:domain`, `rdfs:range`, `rdfs:subPropertyOf`, or `owl:inverseOf`) but is
never declared as an `owl:Class`, `owl:ObjectProperty`, or
`owl:DatatypeProperty`. The check SHALL resolve terms nested inside
`owl:unionOf` class expressions, and SHALL exit nonzero when any undeclared
reference exists. This check SHALL NOT require an OWL reasoner.

#### Scenario: Document references an undeclared term
- **WHEN** the validator receives a syntactically valid Turtle file whose
  structural axioms reference a namespace term that is never declared
- **THEN** it exits nonzero and names each undeclared term together with the
  axiom that references it

#### Scenario: Undeclared term nested in a union expression
- **WHEN** the undeclared term appears only as a member of an `owl:unionOf`
  list used as an `rdfs:domain` or `rdfs:range`
- **THEN** the validator still reports it rather than treating the blank-node
  class expression as opaque

#### Scenario: Every referenced term is declared
- **WHEN** all namespace terms referenced by structural axioms are declared
- **THEN** the structural check reports no findings and the validator exit code
  reflects parse validation alone

### Requirement: Isolated Turtle Parse Validation
The repository SHALL provide a dependency definition and validator command for
Turtle documents that parse each requested file with an RDF/Turtle parser and
exit nonzero when parsing fails. The validation dependency SHALL be isolated
from the print-lineage application dependency definitions.

#### Scenario: Valid Turtle document
- **WHEN** the validator receives a syntactically valid Turtle file
- **THEN** it exits successfully and identifies the validated file

#### Scenario: Invalid Turtle document
- **WHEN** the validator receives a Turtle file with invalid syntax
- **THEN** it exits nonzero and reports the parser error without validating the
  file as successful