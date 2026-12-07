## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: TDO-009 Why a todo was dismissed
A user dismissing a todo SHALL be able to give a reason: `Not something to do`, `Already handled`, `Duplicate` or `Wrong details`, or none. The reason SHALL be shown on the todo's page and named in its episode.

#### Scenario: TDO-009.a Already handled teaches nothing
- **GIVEN** a todo created by `todo.create` from a `mail.extract_actions` call
- **WHEN** `alex` dismisses it as `Already handled`
- **THEN** its page SHALL show `Already handled`, its scope SHALL get an episode `rejected` naming `Already handled`, no feedback SHALL be recorded on the call, and it SHALL NOT become an example (MTR-017)
