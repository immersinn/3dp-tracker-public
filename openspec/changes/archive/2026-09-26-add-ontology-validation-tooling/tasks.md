> **PLAN AMENDED 2026-09-25 (post-implementation review).** Sections 0-4 were
> already complete and PR #31 was open when section 5 below was added. Section 5
> is NEW, mostly unstarted work in this same change - do not treat this change as
> delivered until section 5 is complete or explicitly descoped. Rationale: a
> review of `docs/printing-process-ontology-001.ttl` found defects that RDFLib
> parse validation cannot detect, so task 3.2's validation gate passed over a
> broken class hierarchy.

## 0. Start
- [x] 0.1 Check out change and mark as in progress

## 1. Validation environment
- [x] 1.1 Add a root-level `uv` dependency definition pinned to an RDF/Turtle parser compatible with Python 3.13.
- [x] 1.2 Add a validator script that accepts Turtle file paths and exits nonzero for invalid syntax.
- [x] 1.3 Install `uv` and create the isolated Python 3.13 validation environment.

## 2. Agent guidance
- [x] 2.1 Add an `ontology-validation` skill with validation workflow and environment-recreation instructions.

## 3. Ontology correction and verification
- [x] 3.1 Separate organizational projects from intended make targets in the printing-process ontology.
- [x] 3.2 Validate the ontology using the new validator.
- [x] 3.3 Run focused repository checks and review the change set.

## 4. Delivery
- [x] 4.1 Update effort actuals and task completion evidence.
- [x] 4.2 Commit and push the work through a delegated smaller-model handoff.
- [x] 4.3 Open or update a pull request targeting `dev`.  

PR: https://github.com/immersinn/3dp-tracker/pull/31

## 5. Post-review follow-ups (ADDED 2026-09-25)

Flagged by a post-implementation review of the printing-process ontology. Each
item traces to the new `Structural Reference Validation` requirement in this
change's `assistant-skills` spec delta, or to a defect that requirement would
have caught.

- [x] 5.1 Add the missing `Print --PART_OF--> Project` edge to the ontology as
  `:printPartOfProject`. **Already applied in this worktree on 2026-09-25** -
  do not re-add. The print-log save path always writes this edge
  (`docs/workflows.md` sections 5 and 6) but it was absent from the ontology.
- [x] 5.2 Extend `scripts/validate_turtle.py` with the structural reference
  check: report namespace terms referenced by `rdfs:subClassOf`, `rdfs:domain`,
  `rdfs:range`, `rdfs:subPropertyOf`, or `owl:inverseOf` that are never declared
  as a class or property, resolving `owl:unionOf` members, and exit nonzero on
  findings. Parse validation alone passed the ontology while five references to
  a deleted `:ThingToBeMade` class were live, so this closes the task 3.2 gap.
- [x] 5.3 Update `.github/skills/ontology-validation/SKILL.md` to document the
  structural check, its output, and its exit behavior.
- [x] 5.4 Fix the `:includes` domain trap. `:includes` is
  `rdfs:subPropertyOf :hasPlanStep` with `rdfs:domain :Project`, but
  `:hasPlanStep` now has `rdfs:domain :MakeTarget` while `:Project` is
  `rdfs:subClassOf :MakeProject`. Any use of `:includes` therefore re-infers
  `Project ⊑ MakeTarget`, collapsing the MakeProject/MakeTarget split that task
  3.1 introduced. Widen `:plannedFor`/`:hasPlanStep` to range over
  `owl:unionOf ( :MakeProject :MakeTarget )`, or give `:MakeProject` its own
  plan-association property and re-parent `:includes` under it.
- [x] 5.5 Replace the over-strong `owl:inverseOf` assertions on `:spawned`,
  `:exportedTo`, `:derivedFromSource`, `:hasOutput`, and `:printedAs` with
  `rdfs:subPropertyOf [ owl:inverseOf prov:X ]`. As written, `:spawned` and
  `:exportedTo` are both declared `owl:inverseOf prov:wasDerivedFrom`, which
  entails `:spawned ≡ :exportedTo` and applies both of their incompatible
  domains to every use of either; `:derivedFromSource` chains further and leaks
  its `CADFile`/`SourceLink` domain and range onto every PROV-O consumer of
  `prov:wasDerivedFrom`.
- [x] 5.6 Add the `Print --PART_OF--> Project` row to `docs/data-model.md`'s
  organizational edge table, noting that `PART_OF` sits in the traversal
  allowlist (`graph.py`) and so is walked by lineage traversal despite being an
  organizational grouping. Deferred from 5.1 because `docs/data-model.md` is
  outside this change's declared affected files - descope to a follow-up change
  if that boundary should hold.
- [x] 5.7 Re-run the validator (parse + structural) over the ontology, update
  `effort.md` actuals for this section, and update PR #31.
- [x] 5.8 Add CLI coverage for valid, malformed, missing, and multiple Turtle
  file inputs.
