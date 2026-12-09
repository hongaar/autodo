## ADDED Requirements

### Requirement: MTR-019 Card details from the extraction
For each todo it returns, `mail.extract_actions` SHALL also be able to return the card details of TDO-011, and `mail-sweep` SHALL pass them to `todo.create` with the todo (MTR-010). Details that do not match the schema SHALL be left out, and the todo SHALL still be requested. The eval set SHALL hold at least 3 cases with details.

#### Scenario: MTR-019.a Card details come with the todo
- **GIVEN** a fake model that triages a mail as `action` and extracts the todo `Sign the daycare renewal` with the why line `Due Friday. Sign it in the parent portal.`, two steps and the done words `I've signed it`
- **WHEN** `mail-sweep` runs
- **THEN** the todo SHALL carry that why line, those steps and those done words

#### Scenario: MTR-019.b A bad detail is left out
- **GIVEN** a fake model that extracts a todo with the link `javascript:alert(1)`
- **WHEN** `mail-sweep` runs
- **THEN** the todo SHALL be requested without the link
