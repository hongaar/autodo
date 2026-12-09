## ADDED Requirements

### Requirement: TDO-010 Putting a todo off
A user SHALL be able to put an open todo off until tomorrow or until next week. A todo put off SHALL NOT be a card (BRF-008) until 08:00 on the next day, or on the same weekday a week later, and SHALL keep its due date. Putting off SHALL be recorded with the user as actor and SHALL be undoable. A todo that is done or dismissed SHALL NOT be put off.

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

### Requirement: TDO-011 Card details on a todo
A todo SHALL be able to carry, besides its title: a why line of at most 120 characters, an explanation, up to 5 steps, one `http` or `https` link with a label, up to 5 copyable details (label and value), a drafted message with an optional recipient address, and the words of its done and open buttons. `todo.create` SHALL accept them, checked against its schema. A todo without them SHALL still be a card, with plain words for its buttons.

#### Scenario: TDO-011.a Details are kept
- **WHEN** the assistant requests `todo.create` for `Sign the daycare renewal` with the why line `Due Friday. Sign it in the parent portal.`, three steps, the link `https://portal.example.com` labelled `Open the portal` and the done words `I've signed it`
- **THEN** the todo SHALL keep them, and its card SHALL show them (BRF-012)

#### Scenario: TDO-011.b A link that is not a web address is refused
- **WHEN** the assistant requests `todo.create` with the link `javascript:alert(1)`
- **THEN** the call SHALL fail as `invalid input` naming the link, and no todo SHALL be created
