## ADDED Requirements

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
