# Proposal: Today, the report

## Why

The home page stacks up to eight sections and its main interaction is approving proposals (#177,
`docs/redesign/guidelines.md` §1). The redesign replaces it with Today: one weather word worked out from
counts, the few cards that need the person, each with one next step, and two short paragraphs on what is
coming and what was put away. This is slice 4 of the redesign (#198), written against
`docs/redesign/screens.md` §1 and §2.

## What Changes

- **Today in the new frontend** (`frontend/src/screens/today/`) and its JSON API
  (`src/autodo/adapters/web/api/today.py`), behind the new frontend's own address (#195). The old home page
  is frozen and keeps BRF-001 to BRF-005 until the switch-over (#205) removes them.
- **The headline** is one of five states (clear, mostly clear, cloudy, rain, fog), computed from counts in
  core, never by a language model. Fog wins and the sentence under it names the other state.
- **Cards**: every thing that waits for the person is a card, most urgent first, at most three shown with
  "and N more": todos that have come up, todos without a date, open questions, possible duplicate subjects,
  proposed links, mail that needs review, problems (fog), and proposed actions (as questions, ACT-008 in
  `do-it-tell-me-after`). This answers #56.
- **One next step per card**: a question is answered on the card; anything else opens. Done, answer,
  "Tomorrow" (hold for "Next week") and "This isn't for me" each leave a stamped line with Undo.
- **A card, opened**: kind and area, title, explanation, facts, steps, a go-there link, copyable details,
  where it came from, and the actions. autodo never sends, pays or signs; a drafted reply opens in the
  person's own mail app.
- **Card details on todos**: a todo can carry a why line, an explanation, steps, a link, copyable details and
  the words of its done button. `mail.extract_actions` returns them with each todo.
- **Putting a todo off** until tomorrow or next week, as a first-class answer.
- **The outlook**: what is coming in the next 14 days, with its state where autodo knows it.
- **Put away**: what autodo did since the start of yesterday, as counts per place that link to the receipt,
  and the count of mail that did not need the person (answers #46, without a new workload).
- **Fog**: a problem (a connection autodo cannot reach, a failed job, a failing health check) is one card
  with one fix, once, instead of an indicator, a warning list and a "behind" section.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `assistant/briefing`: ADDED BRF-006 to BRF-015 (Today and its API, the headline, what becomes a card, the
  order, one next step, done and Undo, the opened card, the outlook, put away, fog).
- `tasks/todos`: ADDED TDO-010 (putting a todo off), TDO-011 (card details on a todo).
- `mail/triage`: ADDED MTR-019 (`mail.extract_actions` returns card details with each todo).

`tasks/deadlines` and `platform/system-health` keep their requirements: deadlines reach Today through the
todos they already create (TSK-003), and health checks are read as they are (HLT-007 stays for the old UI).

## Scenario IDs

| ID | State |
|---|---|
| BRF-006.a, BRF-006.b | new |
| BRF-007.a to BRF-007.f | new |
| BRF-008.a, BRF-008.b, BRF-008.c | new |
| BRF-009.a, BRF-009.b, BRF-009.c | new |
| BRF-010.a, BRF-010.b, BRF-010.c | new |
| BRF-011.a to BRF-011.d | new |
| BRF-012.a, BRF-012.b | new |
| BRF-013.a, BRF-013.b | new |
| BRF-014.a, BRF-014.b, BRF-014.c | new |
| BRF-015.a, BRF-015.b | new |
| TDO-010.a, TDO-010.b, TDO-010.c | new |
| TDO-011.a, TDO-011.b | new |
| MTR-019.a, MTR-019.b | new |

No scenario is removed. BRF-001.a to BRF-005.b stay until #205.

## Constitution check

- **P3, P16 (no money moved, accountable autonomy):** Today never sends, pays or signs. A bill card shows
  payment details to copy; a reminder card shows a draft to send from the person's own mail app (a
  `mailto:` link, nothing leaves through autodo). Every press on a card that changes something (done,
  answer, put off, drop, undo) is recorded with the user as actor.
- **P2, P5 (privacy):** copyable details are shown only to the logged-in user on this instance. No new data
  is sent to a model: `mail.extract_actions` gets the same input as today and only returns more fields.
- **P11 (scopes):** every card carries its area; the area filter shows an area and the areas inside it.
- **P9 (spec first):** this change; the old home keeps its requirements until #205.
- **P1, P14:** no new outbound host and no new LLM egress. The go-there link is opened by the person's
  browser, never fetched by autodo.

No principle is violated.
