## RENAMED Requirements
- FROM: `### Requirement: TDO-002 The todos page`
- TO: `### Requirement: TDO-002 Changing a todo`
- FROM: `### Requirement: TDO-004 A todo's page shows what it follows up`
- TO: `### Requirement: TDO-004 A todo's view shows what it follows up`

## MODIFIED Requirements

### Requirement: TDO-002 Changing a todo
A user SHALL be able to add, edit, mark done, reopen and dismiss a todo, each audited. Open todos come up on Today
(BRF-008).

#### Scenario: TDO-002.a Open todos in due order
- **GIVEN** today is `2027-02-10` and the open todos `B` due `2027-02-01`, `A` due `2027-02-20` and `C` without a due date, and the done todo `D`
- **WHEN** the open todos are listed
- **THEN** they SHALL be `B` marked `overdue`, then `A`, then `C`, and `D` SHALL be listed only among the done ones

#### Scenario: TDO-002.b Marking done and reopening
- **GIVEN** the open todo `A`
- **WHEN** `alex` marks `A` done and then reopens it
- **THEN** it SHALL be `open` again, and the audit log SHALL record both changes by `alex`

### Requirement: TDO-004 A todo's view shows what it follows up
A todo's view SHALL give its fields, its source and each item it follows up: for a mail, its sender, subject and date; for a document, its title, type and date; for a fact, its subject or scope, the key's label (or the key when it has none) and the value of a date. A sensitive fact SHALL be given only by its subject or scope and key. A todo opened on Today lists the items it follows up as its sources (BRF-012).

#### Scenario: TDO-004.a The mail is shown inline
- **GIVEN** a todo created from the mail `Quote for the new roof`
- **WHEN** the todo is viewed
- **THEN** it SHALL give the mail's sender, subject and date

#### Scenario: TDO-004.b The contract is shown inline
- **GIVEN** a todo that follows up the contract `Energy contract` dated `2026-03-01`
- **WHEN** the todo is viewed
- **THEN** it SHALL give `Energy contract`, type `contract` and `2026-03-01`

#### Scenario: TDO-004.c The deadline is shown inline
- **GIVEN** a todo that follows up the fact `example.expiry` `2027-03-01` of `Family car`, whose key has the label `Example expires`
- **WHEN** the todo is viewed
- **THEN** it SHALL give `Family car`, `Example expires` and `2027-03-01`

### Requirement: TDO-006 Lead time
A todo SHALL have a lead time: a whole number of days from 0 to 365, 7 by default, which says how long before its due date it comes up (BRF-008, CAL-003). A lead time outside that range, or one set on a todo without a due date, SHALL be refused naming the field.

#### Scenario: TDO-006.a A todo with a lead time
- **WHEN** `alex` adds the todo `File the tax return` due `2027-05-01` with a lead time of 30 days
- **THEN** it SHALL have a lead time of 30 days and come up on `2027-04-01`

#### Scenario: TDO-006.b Invalid lead times are refused
- **WHEN** a todo is saved with a lead time of `400` days, or with a lead time of `3` days and no due date
- **THEN** it SHALL be refused naming the lead time, and nothing SHALL change

### Requirement: TDO-009 Why a todo was dismissed
A user dismissing a todo SHALL be able to give a reason: `Not something to do`, `Already handled`, `Duplicate` or `Wrong details`, or none. The reason SHALL be kept with the todo and named in its episode.

#### Scenario: TDO-009.a Already handled teaches nothing
- **GIVEN** a todo created by `todo.create` from a `mail.extract_actions` call
- **WHEN** `alex` dismisses it as `Already handled`
- **THEN** it SHALL keep `Already handled`, its scope SHALL get an episode `rejected` naming `Already handled`, no feedback SHALL be recorded on the call, and no example SHALL be stored (MTR-025)

