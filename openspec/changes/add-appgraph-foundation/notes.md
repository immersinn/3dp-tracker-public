# Working Notes — add-appgraph-foundation

Living notes for iterating on this change. Newest iteration first in the
log; decisions move from **Open** → **Proposed** → **Accepted** in
`design.md` as we converge.

## Iteration Log

| # | Date | Summary |
| --- | --- | --- |
| 3 | 2026-10-24 | Answered Q2/Q4/Q5/Q6/Q9; Q8 deferred to the worked example. Proposed D13 (user stories split into `Actor` + `Goal` graph facts). Proposed identifier scheme and test-tag grammar (`identifiers.md`). Added worked example (`examples/`): findings F1–F12, D12 → no `implements` tags, new D14–D16, Q10. |
| 2 | 2026-10-21 | Accepted D1 (portable core in `tools/appgraph/`, repo-specific content outside it), D5 (inline test tags + explicit KG facts, new test-authoring skill), D7 (CLI + skills, no MCP yet). Agent targets: Claude Code + GitHub Copilot. Added D11, D12. |
| 1 | 2026-10-21 | Initial scaffold from `source-prompt.md`; review feedback, decision stubs D1–D10, phasing, user-story stubs. |

## Review Feedback on the Source Prompt (iteration 1)

### What is strong

- **Agents as the primary user** is the right framing and should drive every
  decision: the graph must be cheap for an agent to query, and safe for an
  agent to write to.
- **Generic SDLC layer vs. project domain layer** mirrors the two-layer split
  already used in `printing-process.ttl` (process layer + domain-alignment
  layer). We should copy that pattern deliberately.
- **Diagrams as first-class graph citizens** is a differentiator. This repo
  already authors Mermaid sequence diagrams in `design.md` files (e.g. the
  ontology-grounded agent), so there is real source material to test against.
- **UAT → integration/unit tests → code** chain matches how the
  ontology-grounded agent UAT was actually structured.

### Gaps and risks to resolve

1. **OpenSpec already is the requirements store.** Specs have Requirements
   and Scenarios with stable headings. AppGraph should *ingest* OpenSpec
   rather than introduce a parallel requirement-authoring format, or the two
   will drift. Scenarios are a natural unit for "acceptance criterion".
2. **Authored vs. derived facts is the central design question** (D4).
   Commits, code symbols, and test inventories change constantly; if they
   are hand-maintained or committed as generated Turtle, the graph will be
   stale or merge-conflict heavy. Only facts a human/agent *decides* (trace
   links, story → requirement, diagram bindings, rationale) should be
   committed; everything else regenerates.
3. **Where do trace links live?** (D5) The most durable place for
   "test X verifies scenario Y" is next to the test (pytest marker /
   decorator / docstring tag) so it moves with the code. A central mapping
   file is easier to start but rots on refactor.
4. **IRI stability** for code units (D9). Paths and symbol names change on
   refactor. Need a scheme that survives renames, or at least detects
   orphaned links via SHACL.
5. **"Reasoning" needs a concrete definition.** For the MVP, recommend:
   SHACL for completeness/consistency + named SPARQL queries for trace and
   impact. Transitive closure over a few properties (e.g. `dependsOn`,
   `partOf`) covers most "hidden dependency" value without an OWL reasoner.
   The ontology-grounded agent explicitly excluded OWL/SHACL; AppGraph would
   introduce SHACL (`pyshacl`) as a dev-tool dependency only.
6. **Scope is very wide.** Repos/branches/commits/PRs/issues/deployments/
   logs are each their own extractor and data-volume problem. Recommend the
   MVP stops at requirements ↔ scenarios ↔ tests ↔ code (+ diagrams next),
   which delivers the traceability and impact-analysis goals; delivery
   history and deployment come later.
7. **The NL → graph write loop is under-specified.** The prompt's primary
   goal ("translating user asks into formalized representations") implies
   agents *write* to the graph. Need: a patch format, validation gate,
   review via normal PR, and conflict handling (D8).
8. **Reuse vs. invent vocabulary.** OSLC (RM/QM/CM) covers requirement /
   test case / test result / change request; DOAP covers repositories;
   PROV-O (already imported) covers derivation and activity. Worth a
   time-boxed evaluation before inventing terms (D2).
9. **Portability.** Since the SDLC layer is meant to be generic across
   projects, the tooling should not live inside `tools/print-lineage`.
   Decide whether it starts as `tools/appgraph` here and is extracted later
   (D1).
10. **"Navigable representation for team members"** — unclear if this means
    a UI (react-flow already exists in `print-lineage-ui`), generated
    Markdown/Mermaid views, or both. Proposed: generated views first, UI
    later (D10).

### Naming

The prompt title says **AppGraph**; the file is named *application-kg*.
Using **AppGraph** (capability id `app-graph`) unless we decide otherwise.

## Open Questions (for next iteration)

- ~~Q1. Is AppGraph intended to be reused in other repos soon (drives D1)?~~
  **Answered (it.2):** design core components as portable tools/packages
  in this repo; anything repo-specific lives outside the core.
- ~~Q2. Should derived graph output ever be committed (e.g. a snapshot per
  release) or always rebuilt?~~ **Proposed (it.3):** always rebuild; maybe a
  per-release snapshot later.
- Q3. Which agent runtimes must be supported first — Claude Code, Copilot
  CLI, the in-app lineage agent, or all? (drives D7 / hooks)
  **Answered (it.2):** Claude Code + GitHub Copilot.
- ~~Q4. Do user stories become a first-class authored artifact (new files),
  or are they extracted from `user-stories.md` in OpenSpec changes?~~
  **Answered (it.3):** they stay with the corresponding specs. See
  "Do we still need user stories?" below and D13.
- ~~Q5. Should archived OpenSpec changes be ingested as history
  ("requirement introduced by change X")?~~ **Proposed (it.3):** yes.
- ~~Q6. Is GitHub the only forge to model in Phase 3?~~ **Proposed (it.3):**
  yes, behind an extractor plugin interface.
- ~~Q7. Appetite for an MCP server as the agent interface vs. CLI + skills?~~
  **Answered (it.2):** MCP is too heavy for a first pass; CLI + skills.
- Q8. Should production code also carry `appgraph: implements` tags (D12),
  or are test tags + extracted code units enough? **See worked-example
  findings in `examples/README.md`.**
- Q9. How should generic skills be kept in sync across `.claude/skills/` and
  `.github/skills/` (D11)? Is there an existing sync convention?
  **Answered (it.3, from repo):** `.claude/skills` is a symlink to
  `.github/skills`, so there is one source and nothing to sync between the
  two. D11 only has to decide how generic skills get from
  `tools/appgraph/skills/` into `.github/skills/` (copy, symlink, or
  install command).
- Q10. Where do *current* sequence/flow diagrams live? Today the best ones
  are in archived changes' `design.md` (examples F9). Options:
  `openspec/specs/<cap>/design.md`, or treat archived diagrams as history.

## Do we still need user stories? (it.3)

Question raised in it.3: if we have clear specs, expected behavior
(scenarios), and flow/sequence diagrams, do canonical user stories still
earn their place?

Breaking a classic story ("As a **maker**, I want **X**, so that **Y**")
into parts and checking where each part already lives:

| Story part | Already covered by | Covered? |
| --- | --- | --- |
| *I want X* (behavior) | Requirement text + scenarios | Yes, and more precisely |
| How X happens | Sequence / flow diagrams | Yes |
| Acceptance criteria | Scenarios (WHEN/THEN) | Yes |
| *As a ...* (who) | Diagram actors, sometimes | Partly; not linked to requirements |
| *so that Y* (why) | Proposal "Why" sections, prose only | No; not linked to anything |

**Conclusion (proposed, D13):** the story *document* is redundant, but two
of its parts are not: **who** it serves and **why**. They matter for
agents because they:

- let an agent tell whether a new ask conflicts with an existing goal or
  just extends it;
- let impact analysis answer "which users/goals does this change affect?",
  not only "which tests?";
- give a reason to keep, or to remove, a requirement when specs change.

So instead of a `UserStory` class, AppGraph models:

- `ag:Actor`: a role (maker, reviewer, API client, coding agent). The same
  node that diagram actors bind to.
- `ag:Goal`: an outcome an actor wants, in a sentence.
- `requirement ag:serves goal`, `goal ag:heldBy actor`.

`user-stories.md` files in OpenSpec changes stay useful as a planning
format. An extractor can turn them into Actor + Goal + `serves` facts, but
they are not a canonical artifact. A natural-language request handled by
the "formalize an ask" workflow (US-3) becomes a Goal (if new) plus
requirement changes, with the request recorded as provenance.

## Parking Lot

- Neo4j / graph DB migration path (project.md mentions one for print-lineage).
- Linking print-lineage runtime instances (actual prints) to the domain
  layer — out of scope; AppGraph is about the *application*, not its data.
- Effort tracking (`effort.md` actuals) as graph facts.
