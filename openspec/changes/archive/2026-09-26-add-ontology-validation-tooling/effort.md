# Level of Effort: Add ontology validation tooling

## Estimated

**T-shirt size:** Small
**Estimated time:** 30-45 minutes (+25 min amended 2026-09-25 for section 5)

### Basis for estimate

- **Scope:** A small isolated Python environment, one validation script, one
  agent skill, and a focused ontology correction.
- **Dependencies/architecture:** Adds RDFLib only to the validation
  environment; Docker and application dependency definitions remain untouched.
- **Sequencing:** Environment setup precedes validation; ontology validation
  follows the semantic correction.

## Actual

_Fill in continually as each top-level `tasks.md` section is completed._

| Section | Task(s) | Estimate | Work time | Effort vs. estimate | Token/tool usage (if observable) | Notes |
|---|---|---:|---|---|---|---|
| 0. Start | 0.1 | 2 min | 1 min | Under | Not observable | Created `copilot/add-ontology-validation-tooling` from `origin/dev` in `../wt-add-ontology-validation-tooling`. |
| 1. Validation environment | 1.1-1.3 | 12 min | 8 min | Under | Not observable | Added pinned RDFLib 7.1.4, a lockfile, and a Python 3.13 `.venv`; validator succeeds for the ontology and exits 1 for malformed Turtle. |
| 2. Agent guidance | 2.1 | 6 min | 2 min | Under | Not observable | Added the `ontology-validation` skill with validation and recreation commands. |
| 3. Ontology correction and verification | 3.1-3.3 | 15 min | 4 min | Under | Not observable | Replaced undefined `ThingToBeMade` references with the `MakeProject`/`MakeTarget` model, validated the ontology, checked the lockfile, ran Ruff, strict OpenSpec validation, and `git diff --check`. |
| 4. Delivery | 4.1-4.3 | 10 min | 10 min | On estimate | Not observable | Delivery work: staged and committed the declared files, pushed branch to origin, and created draft PR (https://github.com/immersinn/3dp-tracker/pull/31); validator checks run (see PR body). |
| 5. Post-review follow-ups (added 2026-09-25) | 5.1-5.8 | 25 min | 17 min | Under | Not observable | Added structural reference validation, fixed ontology property semantics, documented `Print --PART_OF--> Project`, and added CLI tests for valid, malformed, missing, and multiple inputs. |
| **Total actual** | | **55-70 min** | **42 min** | **Below estimate** | **Not observable** | **Sum of section actuals above (42 min)** |

**Variance vs. estimate:** Below estimate (42 vs 55-70 min).
**Root cause (if variance > ~25%):** The post-review corrections were
localized to the ontology and validator, and the existing isolated environment
and validation command were reused.