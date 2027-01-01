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

### Requirement: TDO-003 The todo.create tool
The `todos` module SHALL declare the tool `todo.create` with effect class `internal` and default level `act_with_undo`. It SHALL create an open todo in the request's scope with a title, an optional due date and a link `follows_up` to the item it came from. Its inverse SHALL remove the todo. The link type `follows_up` SHALL be declared from a todo to any item (LNK-001).

#### Scenario: TDO-003.a Create and undo
- **GIVEN** a mail in `Household`
- **WHEN** the assistant requests `todo.create` for it with the title `Pay the plumber` and due date `2027-02-15`, and a user then undoes the action
- **THEN** the todo SHALL have been open with a `follows_up` link to the mail, and after the undo it SHALL no longer be listed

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

### Requirement: TDO-005 Corrections of the assistant's todos
When a user dismisses, or edits the title or due date of, a todo that came from a workload call, an episode SHALL be recorded in its scope (`rejected` for a dismissal, `corrected` for an edit) naming the todo (MEM-003).

#### Scenario: TDO-005.a Dismissing an assistant's todo
- **GIVEN** a todo created by `todo.create` from a `mail.extract_actions` call
- **WHEN** `alex` dismisses it
- **THEN** its scope SHALL get an episode `rejected` naming the todo

#### Scenario: TDO-005.b Editing an assistant's todo
- **GIVEN** the same todo with the due date `2027-02-15`
- **WHEN** `alex` changes its due date to `2027-02-28`
- **THEN** its scope SHALL get an episode `corrected` naming the todo

### Requirement: TDO-006 Lead time
A todo SHALL have a lead time: a whole number of days from 0 to 365, 7 by default, which says how long before its due date it comes up (BRF-008, CAL-003). A lead time outside that range, or one set on a todo without a due date, SHALL be refused naming the field.

#### Scenario: TDO-006.a A todo with a lead time
- **WHEN** `alex` adds the todo `File the tax return` due `2027-05-01` with a lead time of 30 days
- **THEN** it SHALL have a lead time of 30 days and come up on `2027-04-01`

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
A user dismissing a todo SHALL be able to give a reason: `Not something to do`, `Not needed`, `Already handled`, `Duplicate` or `Wrong details`, or none. The reason SHALL be kept with the todo and named in its episode.

#### Scenario: TDO-009.a Already handled teaches nothing
- **GIVEN** a todo created by `todo.create` from a `mail.extract_actions` call
- **WHEN** `alex` dismisses it as `Already handled`
- **THEN** it SHALL keep `Already handled`, its scope SHALL get an episode `rejected` naming `Already handled`, and no example SHALL be stored (MTR-025)

### Requirement: TDO-010 Putting a todo off
A user SHALL be able to put an open todo off until tomorrow, for three days or until next week. A todo put off SHALL NOT be a card (BRF-008) until 08:00 on the next day, three days later, or on the same weekday a week later, and SHALL keep its due date. Putting off SHALL be recorded with the user as actor and SHALL be undoable. A todo that is done or dismissed SHALL NOT be put off.

#### Scenario: TDO-010.a Tomorrow
- **GIVEN** it is `2026-12-09 15:00` and the open todo `Sign the daycare renewal` due `2026-12-11`
- **WHEN** `alex` puts it off until tomorrow
- **THEN** it SHALL NOT be a card until `2026-12-10 08:00`, SHALL be one from then on, and its due date SHALL stay `2026-12-11`

#### Scenario: TDO-010.b Next week, and undone
- **GIVEN** it is Wednesday `2026-12-09` and an open todo
- **WHEN** `alex` puts it off until next week, and then undoes that
- **THEN** it SHALL first not be a card until `2026-12-16 08:00`, and after the undo it SHALL be a card again

#### Scenario: TDO-010.c Only open todos
- **WHEN** a user puts off a todo that is `done`
- **THEN** the request SHALL be refused, and nothing SHALL change

#### Scenario: TDO-010.d In three days
- **GIVEN** it is `2026-12-09 15:00` and an open todo
- **WHEN** `alex` puts it off for three days
- **THEN** it SHALL NOT be a card until `2026-12-12 08:00`

### Requirement: TDO-011 Card details on a todo
A todo SHALL be able to carry, besides its title: a why line of at most 120 characters, an explanation, up to 5 steps, one `http` or `https` link with a label, up to 5 copyable details (label and value), a drafted message with an optional recipient address, and the words of its done and open buttons. `todo.create` SHALL accept them, checked against its schema. A todo without them SHALL still be a card, with plain words for its buttons.

#### Scenario: TDO-011.a Details are kept
- **WHEN** the assistant requests `todo.create` for `Sign the daycare renewal` with the why line `Due Friday. Sign it in the parent portal.`, three steps, the link `https://portal.example.com` labelled `Open the portal` and the done words `I've signed it`
- **THEN** the todo SHALL keep them, and its card SHALL show them (BRF-012)

#### Scenario: TDO-011.b A link that is not a web address is refused
- **WHEN** the assistant requests `todo.create` with the link `javascript:alert(1)`
- **THEN** the call SHALL fail as `invalid input` naming the link, and no todo SHALL be created

### Requirement: TDO-012 Steps written when a todo is opened
An open todo without steps SHALL get 1 to 5 steps when its card is opened (BRF-012), from one call of the workload `todo.how` with its title, due date and explanation, the summary of the mail it follows up (MTR-002) and the area's context (MEM-002). They SHALL be checked as TDO-011 and kept on the todo with the assistant as actor. A failed or refused call SHALL keep no steps.

#### Scenario: TDO-012.a Written once
- **GIVEN** the open todo `Confirm the newsletter subscription` without steps, following up a mail from `news@example.com`, and a fake model that answers `todo.how` with two steps
- **WHEN** its card is opened twice
- **THEN** there SHALL be one `todo.how` call, whose request holds the mail's subject and no HTML, and the todo SHALL keep the two steps

#### Scenario: TDO-012.b No model, no steps
- **GIVEN** the same todo and no AI model to call
- **WHEN** its card is opened
- **THEN** the card SHALL be opened without steps, and the todo SHALL keep none

### Requirement: TDO-013 What a step offers
A step of a todo SHALL be able to carry up to two actions, each one of: `open` (an `http` or `https` address), `copy` (a value of at most 200 characters), `call` (a phone number), `write` (a mail address) or `paper` (a paper of the followed mail). They SHALL be kept on the todo with its steps. A todo's steps without actions SHALL stay as they are.

#### Scenario: TDO-013.a Actions are kept
- **GIVEN** a mail with the link `cast your vote` to `https://stem.example.com/v` and the text `Voting code 48-2210`
- **WHEN** a todo is made from it with a step that opens that link and a step that copies `48-2210`
- **THEN** the todo SHALL keep the steps, the first with `open` to `https://stem.example.com/v` and the second with `copy` of `48-2210`

#### Scenario: TDO-013.b Call and write
- **GIVEN** a mail holding `020 555 0123` and `office@example.com`
- **WHEN** a todo is made from it with a step that calls the number and a step that writes to the address
- **THEN** the steps SHALL offer `call` and `write` with them

#### Scenario: TDO-013.c A paper of the mail
- **GIVEN** a mail whose attachment `Trip-form.pdf` became a paper
- **WHEN** a todo is made from it with a step that opens that attachment
- **THEN** the step SHALL offer `paper` with that paper

#### Scenario: TDO-013.d At most two
- **WHEN** an answer gives a step three valid actions
- **THEN** the todo SHALL keep the first two

#### Scenario: TDO-013.e Steps from before
- **GIVEN** a todo stored with two steps and no actions
- **WHEN** it is read
- **THEN** it SHALL have the same two steps, without actions

### Requirement: TDO-014 Actions come from the mail
Every address and value of a step's action SHALL come from the mail the todo follows up. A link SHALL be given by its number in the request (MTR-046), and autodo SHALL look up its address. A copied value, a phone number and a mail address SHALL be kept only when the mail holds them, white space aside. An action that fails a check SHALL be left out and the step kept. autodo SHALL NOT fetch or open a link.

#### Scenario: TDO-014.a A number that is not there
- **WHEN** an answer gives a step the link number 9 of a mail with two links
- **THEN** the step SHALL be kept without an action

#### Scenario: TDO-014.b A value the mail does not hold
- **WHEN** an answer gives a step the value `99-0000` to copy, and the mail does not hold it
- **THEN** the step SHALL be kept without an action

### Requirement: TDO-015 The site a step names
A step that names a site SHALL open that site when the mail's text, one of its links or its sender's address names the site too, and SHALL open a link instead only when that link goes to the named site itself. This SHALL also hold for a stored todo when its card is opened. A link whose words name one site while its address goes to another SHALL NOT become an action.

#### Scenario: TDO-015.a The named site wins
- **GIVEN** a mail from `news@example.com` with a link to `https://click.example.net/x`
- **WHEN** an answer gives the step `Go to example.com and log in` that link's number
- **THEN** the step SHALL open `https://example.com` and not the link

#### Scenario: TDO-015.b A site the mail does not name
- **WHEN** an answer gives the step `Log in at other.example.org`, and the mail names that site nowhere
- **THEN** the step SHALL have no action

#### Scenario: TDO-015.c Words that hide another site
- **GIVEN** a mail with the link `www.bank.example.com` to `https://login.example.net/bank`
- **WHEN** an answer gives a step that link's number
- **THEN** the step SHALL have no action

#### Scenario: TDO-015.d An older todo that names a site
- **GIVEN** a stored todo without actions whose step names `example.com`, following up a mail from that site
- **WHEN** its card is opened
- **THEN** that step SHALL offer to open `https://example.com`

### Requirement: TDO-016 A todo that asks for a choice
A todo about a new subscription (SUB-005), a last day to cancel or a renewal SHALL offer `Keep it` and `I'll cancel it`; one about a phone that is paid off SHALL offer `Keep my plan` and `I'll switch`. Keeping SHALL mark it done. The other answer SHALL turn the same todo into the thing to do, titled `Cancel <name>` or `Switch to SIM-only: <name>`, with its own open and done words, keeping its due date and what it follows up. autodo itself SHALL cancel nothing.

#### Scenario: TDO-016.a A last day to cancel
- **GIVEN** the open todo `Last day to cancel: Example Insurance` due `2027-01-10`
- **WHEN** a user answers `I'll cancel it`
- **THEN** the same todo SHALL be open as `Cancel Example Insurance`, due `2027-01-10`, and follow up the same date

#### Scenario: TDO-016.b In Dutch
- **GIVEN** the instance language `nl` and a todo for the new subscription `Example Streaming`
- **WHEN** a user opens its card and gives the second answer
- **THEN** the answers SHALL have been `Houden` and `Ik zeg het op`, and the todo SHALL be `Example Streaming opzeggen`

### Requirement: TDO-017 Own words for one thing to do
A todo autodo made by rule with one thing to do SHALL have open and done words of its kind, in the instance language: comparing offers, renewing a passport, ID card or driving licence, renewing a bank connection, and following up a mail. Words a todo carries itself (TDO-011) SHALL go first.

#### Scenario: TDO-017.a Renewing a passport
- **GIVEN** a todo from the deadline `id_document.passport.expiry`
- **WHEN** its card is read
- **THEN** it SHALL have the open words `How to renew it` and the done words `I've renewed it`

#### Scenario: TDO-017.b Comparing offers
- **GIVEN** a todo from the deadline `contract.fixed_until`
- **WHEN** its card is read
- **THEN** it SHALL have the open words `How to compare` and the done words `I've compared them`

### Requirement: TDO-018 The due date stays out of the title
When `todo.create` is given a due date, it SHALL drop that same date from the end of the title, with the word or punctuation that leads to it (such as `before`, `by`, `voor`, `uiterlijk` or brackets), written in numbers or with the month's name in English or Dutch, with or without its weekday or year. The action log SHALL name the todo by the same title. A date that is not the due date, a date that no such word or punctuation leads to, and a title a user types SHALL stay as they are.

#### Scenario: TDO-018.a The due date is dropped
- **WHEN** the assistant requests `todo.create` with due date `2027-01-11` and the title `Renew the bank connection before January 11, 2027`, and another with the title `Vernieuw de bankkoppeling voor 11-01-2027`
- **THEN** the todos SHALL be titled `Renew the bank connection` and `Vernieuw de bankkoppeling`, both due on `2027-01-11`, and the action log SHALL name them by those titles

#### Scenario: TDO-018.b Another date stays
- **WHEN** the assistant requests `todo.create` with due date `2027-01-11` and the title `Prepare the meeting on 14 January`, or with the title `Pay the invoice of 11 January`
- **THEN** the title SHALL be kept as it is

#### Scenario: TDO-018.c A user's own title stays
- **WHEN** `alex` adds the todo `Call the bank before 11 January` with due date `2027-01-11`
- **THEN** its title SHALL be `Call the bank before 11 January`
