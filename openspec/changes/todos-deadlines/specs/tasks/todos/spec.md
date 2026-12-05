## ADDED Requirements

### Requirement: TDO-006 Lead time
A todo SHALL have a lead time: a whole number of days from 0 to 365, 7 by default, which says how long before its due date it comes up (BRF-004, CAL-003). A lead time outside that range, or one set on a todo without a due date, SHALL be refused naming the field. The todo's page SHALL show the lead time and the date it comes up.

#### Scenario: TDO-006.a A todo with a lead time
- **WHEN** `alex` adds the todo `File the tax return` due `2027-05-01` with a lead time of 30 days
- **THEN** its page SHALL show a lead time of 30 days and that it comes up on `2027-04-01`

#### Scenario: TDO-006.b Invalid lead times are refused
- **WHEN** a todo is saved with a lead time of `400` days, or with a lead time of `3` days and no due date
- **THEN** it SHALL be refused naming the lead time, and nothing SHALL change

### Requirement: TDO-007 Repeating todos
A todo with a due date MAY repeat every N days, weeks, months or years, N from 1 to 99. The n-th todo of a series SHALL be due on the series' first due date plus n intervals, or on the month's last day when that day does not exist. Marking a repeating todo done SHALL create the next todo, open, with the same scope, title, notes, lead time, recurrence and `follows_up` links, audited.

#### Scenario: TDO-007.a Marking done creates the next one
- **GIVEN** the todo `Pay the rent` in `Household`, due `2027-01-31`, repeating every month
- **WHEN** `alex` marks it done
- **THEN** an open todo `Pay the rent` due `2027-02-28` repeating every month SHALL exist in `Household`

#### Scenario: TDO-007.b The day of the month is kept
- **GIVEN** the todo from TDO-007.a due `2027-02-28`
- **WHEN** `alex` marks it done
- **THEN** the next todo SHALL be due `2027-03-31`

### Requirement: TDO-008 Ending and taking back a series
Dismissing a repeating todo, or removing its recurrence, SHALL end the series: no next todo SHALL be created. Reopening a todo SHALL remove the next todo of its series if that one is still open and has not been edited, audited.

#### Scenario: TDO-008.a Dismissing ends the series
- **GIVEN** a todo `Water the plants` due `2027-02-01`, repeating every week
- **WHEN** `alex` dismisses it
- **THEN** no open todo `Water the plants` SHALL exist

#### Scenario: TDO-008.b Reopening takes back the next one
- **GIVEN** the todo `Pay the rent` due `2027-01-31`, marked done, with its next todo due `2027-02-28` untouched
- **WHEN** `alex` reopens the first todo
- **THEN** the first todo SHALL be open, and no todo due `2027-02-28` SHALL exist

## MODIFIED Requirements

### Requirement: TDO-004 A todo's page shows what it follows up
A todo's page SHALL show its fields, its source and, inline, each item it follows up, linking to the item's page (LNK-004): for a mail, its sender, subject and date; for a document, its title, type and date; for a fact, its subject or scope, the key's label (or the key when it has none) and the value of a date. A sensitive fact SHALL be shown only by its subject or scope and key.

#### Scenario: TDO-004.a The mail is shown inline
- **GIVEN** a todo created from the mail `Quote for the new roof`
- **WHEN** a user opens the todo
- **THEN** the page SHALL show the mail's sender, subject and date and link to it

#### Scenario: TDO-004.b The contract is shown inline
- **GIVEN** a todo that follows up the contract `Energy contract` dated `2026-03-01`
- **WHEN** a user opens the todo
- **THEN** the page SHALL show `Energy contract`, type `contract` and `2026-03-01` and link to the document

#### Scenario: TDO-004.c The deadline is shown inline
- **GIVEN** a todo that follows up the fact `example.expiry` `2027-03-01` of `Family car`, whose key has the label `Example expires`
- **WHEN** a user opens the todo
- **THEN** the page SHALL show `Family car`, `Example expires` and `2027-03-01` and link to the fact
