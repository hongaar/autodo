## MODIFIED Requirements

### Requirement: TDO-005 Corrections of the assistant's todos
When a user dismisses, or edits the title or due date of, a todo that came from a workload call, an episode SHALL be recorded in its scope (`rejected` for a dismissal, `corrected` for an edit) naming the todo (MEM-003), and `disagree` SHALL be recorded as feedback on the call (MSC-006), except for a dismissal as `Already handled` or `Duplicate` (TDO-009).

#### Scenario: TDO-005.a Dismissing an assistant's todo
- **GIVEN** a todo created by `todo.create` from a `mail.extract_actions` call
- **WHEN** `alex` dismisses it
- **THEN** its scope SHALL get an episode `rejected` naming the todo, and the call SHALL record `disagree` by `alex`

#### Scenario: TDO-005.b Editing an assistant's todo
- **GIVEN** the same todo with the due date `2027-02-15`
- **WHEN** `alex` changes its due date to `2027-02-28`
- **THEN** its scope SHALL get an episode `corrected`, the call SHALL record `disagree`
