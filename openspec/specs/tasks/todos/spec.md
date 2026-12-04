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
A todo's page SHALL show its fields, its source and, inline, the items it follows up: for a mail, its sender, subject and date with a link to the mail's page (LNK-004).

#### Scenario: TDO-004.a The mail is shown inline
- **GIVEN** a todo created from the mail `Quote for the new roof`
- **WHEN** a user opens the todo
- **THEN** the page SHALL show the mail's sender, subject and date and link to it

### Requirement: TDO-005 Corrections of the assistant's todos
When a user dismisses, or edits the title or due date of, a todo that came from a workload call, an episode SHALL be recorded in its scope (`rejected` for a dismissal, `corrected` for an edit) naming the todo (MEM-003), and `disagree` SHALL be recorded as feedback on the call (MSC-006). An edit SHALL also be kept as a personal eval case (MSC-007).

#### Scenario: TDO-005.a Dismissing an assistant's todo
- **GIVEN** a todo created by `todo.create` from a `mail.extract_actions` call
- **WHEN** `alex` dismisses it
- **THEN** its scope SHALL get an episode `rejected` naming the todo, and the call SHALL record `disagree` by `alex`

#### Scenario: TDO-005.b Editing an assistant's todo
- **GIVEN** the same todo with the due date `2027-02-15`
- **WHEN** `alex` changes its due date to `2027-02-28`
- **THEN** its scope SHALL get an episode `corrected`, the call SHALL record `disagree`, and a personal eval case SHALL hold the edited todo
