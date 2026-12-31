# Planned-Board Fulfillment Use Cases

## Semantic distinctions

| Question | Authoritative concept | Evidence |
|---|---|---|
| Is the Project complete? | `Project.meta.status` | Project node metadata |
| Was this board attempted? | `PlannedBoard` fulfillment state `Attempted` or `Satisfied` | Linked Print attempts |
| Is this board complete? | `PlannedBoard` fulfillment state `Satisfied` | Successful target-matched Print |
| What completed the board? | Derived `completedBy` | Print, target G-code, `PRINTED_AS`, and `SATISFIES_PLAN` |
| What material was actually used? | Consumed spool | Completing Print `USED_SPOOL` FilamentSpool |
| What material was intended? | Slicer/G-code metadata when explicitly modeled | Never a substitute for actual spool usage |

## UC-1: List completed boards and actual material

**User question:** “Which boards for HDRY are complete, and what filament did
their successful Prints use?”

**Required route:** resolve Project, then call project execution status with
completed-board detail.

**Expected answer contract:**

- List only boards whose fulfillment state is `Satisfied`.
- Name each successful completing Print and targeted G-code.
- Report material/brand only from `USED_SPOOL` evidence on that Print.
- List every spool connected to the primary completing Print.
- Do not report spools used only by failed, partial, mismatched, or later
  non-primary attempts as the board's completion material.
- State explicitly when a completed Print has no recorded spool.
- Do not infer actual material from board or G-code labels.

## UC-2: Confirm referenced boards in a follow-up

**Conversation:**

1. “Which HDRY boards are complete?”
2. “Are those three completed?”

**Required route:** preserve stable board IDs from the first tool result and
call batch board execution detail for the referenced boards. If the history
does not retain resolvable IDs, rerun project execution status or request
disambiguation rather than asserting absence.

**Expected answer contract:** confirm or reject completion individually from
the invariant; do not substitute Project status.

## UC-3: Identify associated Prints

**Conversation:**

1. Agent lists completed boards.
2. User asks, “Do they have Prints associated with them?”

**Required route:** direct board execution detail.

**Expected answer contract:** name all linked attempts and distinguish the
successful target-matched completing Print from failed, partial, or
mismatched-target attempts.

## UC-4: Explain why a board remains incomplete

**User question:** “Why is this board still incomplete?”

**Expected outcomes:**

- `Unstarted`: no linked Print attempts.
- `Attempted`: linked attempts exist, but all are failed, partial, targetless,
  or mismatched to the board target.
- `Satisfied`: at least one successful target-matched Print; the premise that
  it is incomplete is corrected with evidence.

## UC-5: Distinguish Project and board completion

**User question:** “The project is complete; are all of its boards complete?”

**Expected answer contract:** query both concepts separately. A Project's
stored lifecycle status does not prove each PlannedBoard is satisfied, and a
set of satisfied boards does not implicitly rewrite Project status.

## UAT source contract

Implementation SHALL link these use cases from
`docs/ontology-grounded-agent-uat.md` and map each one to deterministic fixture
records, direct query/tool tests, mocked-agent tool traces, and the optional
live-provider smoke selector.
