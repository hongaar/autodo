## MODIFIED Requirements

### Requirement: MTR-006 The end state of each category
When mailbox actions are on (CON-012), a categorised `INBOX` mail SHALL lead to requests of the mailbox tools (MBX) for its scope, under that scope's autonomy (AUT-013): `noise`: mark read, move to the noise folder; `fyi`: scope label, mark read, move to the completed folder; `action`: scope label and `Action` label, left unread in `INBOX`; `document`: scope label and `Document` label, mark read, move to the completed folder.

#### Scenario: MTR-006.a Noise
- **GIVEN** mailbox actions on, `mail.mark_read` and `mail.move` at `act_with_undo` in `Household`
- **WHEN** a mail in `Household` is triaged `noise`
- **THEN** it SHALL be marked read and moved to the noise folder, and both actions SHALL be in the action log with the triage reason

#### Scenario: MTR-006.b FYI and document
- **GIVEN** mailbox actions on and every mailbox tool at `suggest` in `Household`
- **WHEN** a mail in `Household` is triaged `fyi`, and another `document`
- **THEN** the first SHALL have proposals for the label `Household`, mark read and the move to the completed folder, and the second the same plus the label `Document`

#### Scenario: MTR-006.c Action stays in the inbox
- **GIVEN** mailbox actions on and every mailbox tool at `act_with_undo` in `Example BV`
- **WHEN** a mail in `Example BV` is triaged `action`
- **THEN** it SHALL get the labels `Example BV` and `Action`, stay unread and stay in `INBOX`

#### Scenario: MTR-006.d Mailbox actions off
- **GIVEN** a connection with mailbox actions off
- **WHEN** a mail is triaged
- **THEN** it SHALL get a category, and no mailbox action SHALL be proposed or applied

### Requirement: MTR-016 Todos from mail are tunable
`mail.extract_actions` SHALL declare tuning (TUN-001) of `todos` as an extraction, in the section `How todos
are made from mail`, which a mail's page links to. Its choices (TUN-018):
- `Todos from mail`: `Only clear requests` (default) or `Every action mail`, each adding its sentence, or
  `Never`: no call, and the mail's page shows `No todo: todos from mail are off`
- `At most per mail`: `1`, `2` (default) or `3`; only that many todos of an answer SHALL be kept, in order

#### Scenario: MTR-016.a Only clear requests by default
- **GIVEN** the scope `Household` with the mail module and no tuning setting
- **WHEN** a user opens the Tuning page of `Household`, and the todos of an action mail in `Household` are extracted
- **THEN** the section `How todos are made from mail` SHALL show `Todos from mail` at `Only clear requests` and `At most per mail` at `2`, both `default`, and the `mail.extract_actions` request SHALL carry the sentence of `Only clear requests`

#### Scenario: MTR-016.b The todo choice and maximum apply
- **GIVEN** the area `Household` with `At most per mail` at `1`, the area `Garden` with `Todos from mail` at `Never`, and a fake model that extracts 3 todos
- **WHEN** an action mail in `Household` and one in `Garden` are swept
- **THEN** the mail in `Household` SHALL get only the first todo, no `mail.extract_actions` call SHALL be made for the mail in `Garden`, and its page SHALL show `No todo: todos from mail are off`
