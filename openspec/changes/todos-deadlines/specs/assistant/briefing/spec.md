## MODIFIED Requirements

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
