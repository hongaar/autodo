# assistant/briefing Specification

## Purpose

The page a user lands on (design §5.7): what the assistant did since the user was last here, what is behind or
unreachable, what deadlines are coming, and what waits for the user.

## Requirements

### Requirement: BRF-001 The briefing is the home page
After login, the home page SHALL be the briefing, per user, with the sections `Waiting for you`, `Upcoming deadlines`, `Since you were last here` and `Behind or unreachable`, after `Getting started` (UIX-014) and `Needs attention` when those have something to show. Sections with nothing to show SHALL say so together in one line at the end. The links the home page had before SHALL stay available. Each entry SHALL show its scope (P11).

#### Scenario: BRF-001.a An empty briefing
- **GIVEN** a new instance without actions, deadlines or proposals
- **WHEN** a user logs in
- **THEN** the home page SHALL say for each of the four sections that there is nothing to show, together in one line, and SHALL show no empty card for them

#### Scenario: BRF-001.b Sections with something to show come first
- **GIVEN** one proposal in `Household` and nothing else
- **WHEN** a user opens the home page
- **THEN** `Waiting for you` SHALL be shown as a section with the proposal, and the other three sections SHALL say together, in one line after it, that there is nothing to show

### Requirement: BRF-002 Since you were last here
The section SHALL list the actions the assistant applied and the autonomy changes it made (AUT-007) since the user's previous briefing visit, grouped by scope, newest first, with Undo for `act_with_undo` actions and a count of `act` actions linking to the action log.

#### Scenario: BRF-002.a New actions since the last visit
- **GIVEN** `alex` opened the briefing, and then the assistant applied two `act_with_undo` actions and one `act` action in `Household`
- **WHEN** `alex` opens the briefing again
- **THEN** it SHALL list the two actions with Undo and count one other action, under `Household`

#### Scenario: BRF-002.b Each user has their own last visit
- **GIVEN** the briefing from BRF-002.a
- **WHEN** `alex` opens it once more, and `sam`, who has not seen it, opens it
- **THEN** `alex` SHALL see nothing new, and `sam` SHALL see the three actions

### Requirement: BRF-003 Behind or unreachable
The section SHALL list the connections this instance cannot reach, and the workloads with waiting calls and how many wait with the reason (LLM-006, LLM-007), each with a link to its page. Failed jobs SHALL be shown only in `Needs attention` (JOB-004), not in this section.

#### Scenario: BRF-003.a Waiting work
- **GIVEN** an unreachable local model connection and 3 waiting calls of `memory.update` because no local model is reachable
- **WHEN** a user opens the briefing
- **THEN** it SHALL list the connection as unreachable and `memory.update` with 3 waiting calls and the reason

#### Scenario: BRF-003.b A failed job is not listed twice
- **GIVEN** the latest `sync` run failed and nothing else is behind or unreachable
- **WHEN** a user opens the briefing
- **THEN** `Needs attention` SHALL show the failed sync, and `Behind or unreachable` SHALL say, in the line at the end, that there is nothing to show

### Requirement: BRF-004 Upcoming deadlines
The section SHALL list the deadlines (TSK-001) that are `upcoming` or `overdue`, and the open todos whose due date minus their lead time (TDO-006) is today or earlier, ordered by date, each with its subject or todo, key, and scope, and marked `overdue` when the date has passed. A deadline whose fact has an open todo SHALL be listed once, as that todo. A todo SHALL link to its page.

#### Scenario: BRF-004.a Within and outside the lead time
- **GIVEN** today is `2027-02-10`, the key `example.expiry` with a lead time of 30 days, and the facts `example.expiry` `2027-03-01` for `Family car`, `2027-06-01` for `Jan Jansen` and `2027-02-01` for `Rex`
- **WHEN** a user opens the briefing
- **THEN** it SHALL list `Rex` marked `overdue` and then `Family car`, and SHALL NOT list `Jan Jansen`

#### Scenario: BRF-004.b Todos that are due
- **GIVEN** today is `2027-02-10` and the open todos `Pay the plumber` due `2027-02-08`, `Sign the quote` due `2027-02-15` and `Paint the fence` due `2027-03-01` with the default lead time, `Book the holiday` due `2027-04-01` with a lead time of 60 days, and the done todo `Call the bank` due `2027-02-09`
- **WHEN** a user opens the briefing
- **THEN** it SHALL list `Pay the plumber` marked `overdue`, then `Sign the quote`, then `Book the holiday`, and SHALL list neither `Paint the fence` nor `Call the bank`

#### Scenario: BRF-004.c A deadline with a todo is listed once
- **GIVEN** today is `2027-02-10` and the deadline `example.expiry` `2027-03-01` of `Family car` with its open todo `Example expires: Family car`
- **WHEN** a user opens the briefing
- **THEN** it SHALL list `Example expires: Family car` once, as a todo linking to its page

### Requirement: BRF-005 Waiting for you
The section SHALL show up to five proposals, newest first, each with its description, scope and reason, and Approve and Reject as on the proposals page (ACT-003), or `Review` (UIX-021); then the number of proposals per scope with a link to the queue filtered on that scope. It SHALL also show the proposals to raise autonomy (AUT-006), the open questions (CHT-006), and the subjects the assistant created in the last 7 days, with possible duplicates marked (SBJ-005).

#### Scenario: BRF-005.a What waits
- **GIVEN** two proposals in `Household`, a proposal to raise `example.tag`, one open question, and a subject the assistant created yesterday flagged as a possible duplicate
- **WHEN** a user opens the briefing
- **THEN** it SHALL show both proposals with Approve and Reject, `Household: 2 proposals` linking to the queue filtered on `Household`, the raise proposal, the question and the subject marked as a possible duplicate

#### Scenario: BRF-005.b Deciding on Home
- **GIVEN** seven proposals in `Household`
- **WHEN** a user opens the briefing and approves the first proposal shown
- **THEN** the briefing SHALL have shown five proposals and a link to all seven, the approved action SHALL be applied with the user as decider exactly as when approved on the proposals page, and the user SHALL be back on the home page with a status message naming what was approved
