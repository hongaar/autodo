# tasks/todos Specification

## Purpose

What needs doing, per scope (constitution P11): todos added by a user or by the assistant from mail,
with a due date and a link to what they follow up. Corrections of the assistant's todos teach it (P16).

## Requirements

### Requirement: TDO-001 Todos
A todo SHALL be an item of kind `todo` in exactly one scope, with a title of at most 200 characters, optional notes, an optional due date, a state (`open`, `done` or `dismissed`) and a source (`user` or the workload call that proposed it). A todo without a title, or with a due date that is not a date, SHALL be refused.

#### Scenario: TDO-001.a A user adds a todo
- **WHEN** `alex` adds the todo `Renew the parking permit` due `2027-03-01` to `Household`
- **THEN** it SHALL be `open` in `Household` with source `user`, and the audit log SHALL record it

#### Scenario: TDO-001.b Invalid todos are refused
- **WHEN** a todo with an empty title, or with the due date `next week`, is added
- **THEN** it SHALL be refused naming the field, and no todo SHALL exist

### Requirement: TDO-002 The todos page
A todos page SHALL list the open todos of a scope, or of a scope and its descendants naming each one's scope, ordered by due date with undated ones last, and mark those past their due date `overdue`. Done and dismissed todos SHALL be listed apart, newest first. A user SHALL be able to add, edit, mark done, reopen and dismiss a todo, each audited.

#### Scenario: TDO-002.a Open todos in due order
- **GIVEN** today is `2027-02-10` and the open todos `B` due `2027-02-01`, `A` due `2027-02-20` and `C` without a due date, and the done todo `D`
- **WHEN** a user opens the todos page
- **THEN** it SHALL list `B` marked `overdue`, then `A`, then `C`, and `D` only under done

#### Scenario: TDO-002.b Marking done and reopening
- **WHEN** `alex` marks `A` done and then reopens it
- **THEN** it SHALL be `open` again, and the audit log SHALL record both changes by `alex`

### Requirement: TDO-003 The todo.create tool
The `todos` module SHALL declare the tool `todo.create` with effect class `internal` and default level `act_with_undo`. It SHALL create an open todo in the request's scope with a title, an optional due date and a link `follows_up` to the item it came from. Its inverse SHALL remove the todo. The link type `follows_up` SHALL be declared from a todo to any item (LNK-001).

#### Scenario: TDO-003.a Create and undo
- **GIVEN** a mail in `Household`
- **WHEN** the assistant requests `todo.create` for it with the title `Pay the plumber` and due date `2027-02-15`, and a user then undoes the action
- **THEN** the todo SHALL have been open with a `follows_up` link to the mail, and after the undo it SHALL no longer be listed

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

### Requirement: TDO-005 Corrections of the assistant's todos
When a user dismisses, or edits the title or due date of, a todo that came from a workload call, an episode SHALL be recorded in its scope (`rejected` for a dismissal, `corrected` for an edit) naming the todo (MEM-003), and `disagree` SHALL be recorded as feedback on the call (MSC-006), except for a dismissal as `Already handled` or `Duplicate` (TDO-009). An edit SHALL also be kept as a personal eval case (MSC-007).

#### Scenario: TDO-005.a Dismissing an assistant's todo
- **GIVEN** a todo created by `todo.create` from a `mail.extract_actions` call
- **WHEN** `alex` dismisses it
- **THEN** its scope SHALL get an episode `rejected` naming the todo, and the call SHALL record `disagree` by `alex`

#### Scenario: TDO-005.b Editing an assistant's todo
- **GIVEN** the same todo with the due date `2027-02-15`
- **WHEN** `alex` changes its due date to `2027-02-28`
- **THEN** its scope SHALL get an episode `corrected`, the call SHALL record `disagree`, and a personal eval case SHALL hold the edited todo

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

### Requirement: TDO-009 Why a todo was dismissed
A user dismissing a todo SHALL be able to give a reason: `Not something to do`, `Already handled`, `Duplicate` or `Wrong details`, or none. The reason SHALL be shown on the todo's page and named in its episode.

#### Scenario: TDO-009.a Already handled teaches nothing
- **GIVEN** a todo created by `todo.create` from a `mail.extract_actions` call
- **WHEN** `alex` dismisses it as `Already handled`
- **THEN** its page SHALL show `Already handled`, its scope SHALL get an episode `rejected` naming `Already handled`, no feedback SHALL be recorded on the call, and no example SHALL be stored (MTR-017)
