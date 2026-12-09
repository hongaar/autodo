## MODIFIED Requirements

### Requirement: MTR-010 Todos from action mail
After a mail is categorised `action`, `mail-sweep` SHALL call `mail.extract_actions` (declared by the `mail` module, profile `identifiers_and_entities`, default policy) with the mail's summary (MTR-002) and the scope's context, and request each todo it returns (0 to 3) as `todo.create` following up the mail (TDO-003), with the answer's reason. With none, the mail's page SHALL show `No todo:` and the reason. Its synthetic eval set SHALL hold at least 12 cases, 3 needing no todo.

#### Scenario: MTR-010.a An action mail gets a todo
- **GIVEN** a fake model that triages `Quote for the new roof` as `action` and extracts the todo `Sign and return the quote` due `2027-02-15` with confidence `0.9`, and `todo.create` at `act_with_undo`
- **WHEN** `mail-sweep` runs
- **THEN** the todo SHALL be open in the mail's scope, follow up the mail, and the action SHALL carry the answer's reason

#### Scenario: MTR-010.b An unsure answer only proposes
- **GIVEN** the same mail and a fake model that extracts a todo with confidence `0.4`
- **WHEN** `mail-sweep` runs
- **THEN** the todo SHALL be a pending proposal, whatever the level of `todo.create`

#### Scenario: MTR-010.c A waiting call is tried again
- **GIVEN** no reachable model for `mail.extract_actions`
- **WHEN** `mail-sweep` runs, a model becomes reachable, and it runs again
- **THEN** no todo SHALL exist after the first run, and one SHALL after the second

#### Scenario: MTR-010.d No todo needed
- **GIVEN** a mail triaged `action` and a fake model that extracts no todos with confidence `0.9` and the reason `the payment is collected automatically`
- **WHEN** `mail-sweep` runs
- **THEN** no `todo.create` SHALL be requested, and the mail's page SHALL show `No todo: the payment is collected automatically`

## ADDED Requirements

### Requirement: MTR-016 Todos from mail are tunable
`mail.extract_actions` SHALL declare tuning (TUN-001) of `todos` as an extraction, in the section `How todos
are made from mail`, which a mail's page links to. Its choices (TUN-014):
- `Todos from mail`: `Only clear requests` (default) or `Every action mail`, each adding its sentence, or
  `Never`: no call, and the mail's page shows `No todo: todos from mail are off`
- `At most per mail`: `1`, `2` (default) or `3`; only that many todos of an answer SHALL be kept, in order

#### Scenario: MTR-016.a Only clear requests by default
- **GIVEN** the scope `Household` with the mail module and no tuning setting
- **WHEN** a user opens the Tuning page of `Household`, and the todos of an action mail in `Household` are extracted
- **THEN** the section `How todos are made from mail` SHALL show `Todos from mail` at `Only clear requests` and `At most per mail` at `2`, both `default`, and the `mail.extract_actions` request SHALL carry the sentence of `Only clear requests`

#### Scenario: MTR-016.b The todo choice and maximum apply
- **GIVEN** the scope `Household` with `At most per mail` at `1`, its child `Garden` with `Todos from mail` at `Never`, and a fake model that extracts 3 todos
- **WHEN** an action mail in `Household` and one in `Garden` are swept
- **THEN** the mail in `Household` SHALL get only the first todo, no `mail.extract_actions` call SHALL be made for the mail in `Garden`, and its page SHALL show `No todo: todos from mail are off`

### Requirement: MTR-017 Examples from todo corrections
An example of `mail.extract_actions` SHALL carry the mail's sender (its `from` address), its subject and the
titles of its todos that stand. Dismissing a todo from mail as `Not something to do`, `Wrong details` or
without a reason, or editing its title (TDO-005), SHALL store the example of its mail (TUN-004). `None needed`
SHALL dismiss the mail's open todos as `Not something to do`.

#### Scenario: MTR-017.a A dismissed todo becomes an example
- **GIVEN** the todo `Check the new terms` made from a mail from `news@example.org` with the subject `Our terms are changing` in `Household`
- **WHEN** `alex` dismisses it as `Not something to do`, and the todos of a later action mail from `news@example.org` are extracted
- **THEN** `Household` SHALL have an example of `mail.extract_actions` with `news@example.org`, `Our terms are changing` and `None`, and the later request SHALL carry it

#### Scenario: MTR-017.b None needed from the labelling list
- **GIVEN** an action mail in `Household` with the open todo `Reply to the survey`
- **WHEN** `alex` presses `None needed` on it in the section `How todos are made from mail`
- **THEN** the todo SHALL be dismissed as `Not something to do`, and `Household` SHALL have an example of that mail with `None`

### Requirement: MTR-018 Fewer todos like this
After a user dismisses a todo from mail as `Not something to do`, the confirmation SHALL offer `Make fewer
todos like this`, which opens the section `How todos are made from mail` of the todo's area with the example
of its mail in view.

#### Scenario: MTR-018.a From a dismissed todo to the tuning
- **GIVEN** a todo in `Household` made from a mail
- **WHEN** `alex` dismisses it as `Not something to do` and follows `Make fewer todos like this`
- **THEN** the Tuning page of `Household` SHALL open at the section `How todos are made from mail`, with the example of that mail in view
