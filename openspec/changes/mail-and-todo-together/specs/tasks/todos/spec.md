## MODIFIED Requirements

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
