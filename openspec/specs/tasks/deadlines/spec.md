# tasks/deadlines Specification

## Purpose

Dates the assistant keeps an eye on (ADR 0011): every current fact whose well-known key has a deadline
rule is a deadline, derived when read. When one comes up it gets one todo through the executor, and a
new value settles the old todo (P16). No behaviour depends on a subject kind's or scope's name (P11).

## Requirements

### Requirement: TSK-001 Deadlines
Every current fact with a date value whose well-known key has a deadline rule (SBJ-002) SHALL be a deadline, derived when read: its date, anchor (subject or scope), key label (or the key), scope and source item. Its state SHALL be `overdue` when the date has passed, `upcoming` when the date minus the lead time is today or earlier, otherwise `later`. No behaviour SHALL depend on a subject kind's or scope's name.

#### Scenario: TSK-001.a States of deadlines
- **GIVEN** today is `2027-02-10`, the key `example.expiry` with a lead time of 30 days, and the facts `example.expiry` `2027-03-01` for `Family car`, `2027-06-01` for `Jan Jansen` and `2027-02-01` for `Rex`
- **WHEN** the deadlines are read
- **THEN** `Rex` SHALL be `overdue`, `Family car` `upcoming` and `Jan Jansen` `later`

#### Scenario: TSK-001.b Kind names carry no behaviour
- **GIVEN** two subjects with the same facts and scope, one of kind `car` and one of kind `kind 2`
- **WHEN** their deadlines are read and the daily check (TSK-003) runs
- **THEN** both SHALL have the same states, and their todos SHALL be equal apart from the subject names

### Requirement: TSK-002 The deadlines page
A deadlines page SHALL list the deadlines of a scope, or of a scope and its descendants naming each one's scope, ordered by date, each with its anchor, label, date, state and, when there is one, a link to its todo.

#### Scenario: TSK-002.a The deadlines page
- **GIVEN** the facts of TSK-001.a in `Household`, the key labelled `Example expires`, and a deadline in its child scope `Car`
- **WHEN** a user opens the deadlines page of `Household` with its descendants
- **THEN** it SHALL list `Rex` `overdue`, `Family car` `upcoming` and `Jan Jansen` `later` in date order with `Example expires`, and the one in `Car`, each naming its scope

### Requirement: TSK-003 A deadline that comes up gets a todo
When a deadline is `upcoming` or `overdue`, the assistant SHALL request `todo.create` once for its fact through the executor, the reason naming the key and date. The todo SHALL be due on the date with the key's lead time, in the fact's scope, following up the fact and its source item. It is checked daily and after a keyed fact is stored. A fact SHALL get no second todo, even after its todo is undone or dismissed.

#### Scenario: TSK-003.a The todo is created once
- **GIVEN** today is `2027-02-10`, the key `example.expiry` with a lead time of 30 days, and `todo.create` at `act_with_undo` in `Household`
- **WHEN** the fact `example.expiry` `2027-03-01` is stored for `Family car` in `Household`, and the daily check runs twice
- **THEN** exactly one todo due `2027-03-01` SHALL exist, following up the fact, and the action log SHALL hold one `todo.create` action naming `example.expiry`

#### Scenario: TSK-003.b An undone deadline todo stays undone
- **GIVEN** the todo from TSK-003.a, undone by `alex`
- **WHEN** the daily check runs again
- **THEN** no todo SHALL follow up the fact

### Requirement: TSK-004 Deadline todo titles
A deadline todo SHALL be titled `<label>: <name>`: the key's label, or the key when it has none, and the subject's name; for a fact anchored to a scope, its source item's title, or else the scope's name. The title SHALL never contain the fact's value.

#### Scenario: TSK-004.a Titles from the label and the anchor
- **GIVEN** the key `example.expiry` labelled `Example expires`, and the key `example.review` without a label
- **WHEN** deadline todos are created for `example.expiry` of `Family car` and for `example.review` anchored to `Household` with the source document `Example policy`
- **THEN** they SHALL be titled `Example expires: Family car` and `example.review: Example policy`

### Requirement: TSK-005 A new value settles the old deadline
When a new value replaces a fact that has an open deadline todo (SBJ-003), the assistant SHALL mark that todo done through the executor, as an `internal` action that can be undone, with the reason that the value was replaced. The new fact SHALL get its own todo when it comes up (TSK-003).

#### Scenario: TSK-005.a Renewing settles the todo
- **GIVEN** the open todo `Example expires: Family car` that follows up the fact `example.expiry` `2027-03-01`
- **WHEN** the fact `example.expiry` `2029-03-01` is stored for `Family car`
- **THEN** the todo SHALL be done, the action log SHALL say why, and no open todo SHALL follow up the new fact

#### Scenario: TSK-005.b Undoing reopens it
- **GIVEN** the todo marked done in TSK-005.a
- **WHEN** a user undoes that action
- **THEN** the todo SHALL be open again
