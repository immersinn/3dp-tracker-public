# Spec Delta: print-lineage — Collapsible Source List in Agent Chat

Change: `update-agent-chat-collapsible-sources`

---

## ADDED Requirements

### Requirement: Collapsible Source List per Agent Reply

The Sources list displayed below each agent reply in the AI chat panel SHALL
be collapsible. When an agent reply includes one or more source nodes, the
list SHALL be collapsed by default and a toggle button labeled
"Show N sources" (where N is the source count) SHALL be visible.

Clicking the toggle SHALL expand the list and change the button label to
"Hide sources". Clicking again SHALL collapse it. Each individual reply's
expand/collapse state is independent of other replies.

When a reply has zero sources, no toggle button and no list are rendered
(unchanged from current behaviour).

The expanded source list SHALL render identically to the current pill layout
(node type badge + label, linking to `/lineage/:id`).

The collapsed/expanded state is ephemeral: it is NOT persisted across page
reloads or navigation events.

#### Scenario: Sources start collapsed
- **GIVEN** the agent returns a reply with 3 source nodes
- **WHEN** the agent bubble is first rendered
- **THEN** the source pills are NOT visible and a "Show 3 sources" button is shown

#### Scenario: Toggle expands sources
- **GIVEN** a reply with sources is rendered in collapsed state
- **WHEN** the user clicks the "Show N sources" button
- **THEN** the source pills become visible and the button label changes to
  "Hide sources"

#### Scenario: Toggle collapses sources
- **GIVEN** a reply with sources is rendered in expanded state
- **WHEN** the user clicks the "Hide sources" button
- **THEN** the source pills are hidden and the button label reverts to
  "Show N sources"

#### Scenario: Replies are independent
- **GIVEN** a two-turn conversation where both turns have sources
- **WHEN** the user expands the sources on the first reply
- **THEN** the second reply's sources remain collapsed

#### Scenario: No toggle for empty sources
- **GIVEN** the agent returns a reply with zero source nodes
- **WHEN** the agent bubble is rendered
- **THEN** no toggle button and no source list are shown
