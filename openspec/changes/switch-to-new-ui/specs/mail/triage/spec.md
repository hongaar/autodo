## ADDED Requirements

### Requirement: MTR-025 Todo corrections become examples
An example of `mail.extract_actions` SHALL carry the mail's sender (its `from` address), its subject and the
titles of its todos that stand. Dismissing a todo from mail as `Not something to do`, `Wrong details` or
without a reason, or editing its title (TDO-005), SHALL store the example of its mail (TUN-004).

#### Scenario: MTR-025.a A dismissed todo becomes an example
- **GIVEN** the todo `Check the new terms` made from a mail from `news@example.org` with the subject `Our terms are changing` in `Household`
- **WHEN** `alex` dismisses it as `Not something to do`, and the todos of a later action mail from `news@example.org` are extracted
- **THEN** `Household` SHALL have an example of `mail.extract_actions` with `news@example.org`, `Our terms are changing` and `None`, and the later request SHALL carry it

## MODIFIED Requirements

### Requirement: MTR-024 The Mail screen
The app SHALL have a Mail place: one sentence with the counts, the three folders as tabs, rows with sender, date, gist and `On Today` when the mail has a card, and a sentence with the noise count that links to the receipt filtered on Mail. An opened mail SHALL offer `Read it, put it away` only in `for_reading`, and `Answer in your mail app`. Its find field SHALL search in mail (SRH-014).

#### Scenario: MTR-024.a Reading and putting away
- **GIVEN** the synthetic world
- **WHEN** a user opens Mail, picks `For reading`, opens `Weekly letter, group 5` and presses `Read it, put it away`
- **THEN** the mail SHALL leave the list with a stamped line and Undo, the count in the sentence SHALL drop by one, and the mail SHALL be listed under `Put away`

### Requirement: MTR-002 What the models are sent
The `scope.assign` and `mail.triage` requests for a mail SHALL carry only its sender, recipients, cc, subject, date, attachment names and types, and the first 2000 characters of its text (HTML as text, MIN-008). They SHALL NOT carry the raw message, HTML or attachment contents. Redaction (RED) and the egress log (LLM-009) SHALL apply as for every call.

#### Scenario: MTR-002.a The request is the summary only
- **GIVEN** a mail with an HTML part holding the link `https://tracker.example.com/p.gif`, a text of 5000 characters and the attachment `invoice-2027-001.pdf`
- **WHEN** it is triaged
- **THEN** the request SHALL hold the first 2000 characters of the text and the attachment's name and type, and SHALL NOT hold any HTML markup, the rest of the text or the attachment's bytes

### Requirement: MTR-003 The mail.triage workload
The `mail.triage` workload SHALL be declared by the `mail` module (LLM-001) with profile `identifiers_and_entities`, its policy from the defaults (LLM-016) and a default threshold of `0.7`. It SHALL ship a synthetic eval set covering every category (MSC-002).

#### Scenario: MTR-003.a The workload is declared
- **WHEN** the workloads are listed
- **THEN** `mail.triage` SHALL be there with the mode of the defaults and the threshold `0.7`

#### Scenario: MTR-003.b The eval set covers every category
- **WHEN** the evals of a model are run
- **THEN** the `mail.triage` eval set SHALL be run, and it SHALL hold at least 3 synthetic cases of each of `noise`, `fyi`, `action` and `document`

### Requirement: MTR-008 Correcting the category
A user SHALL be able to change a mail's category. The change SHALL be recorded:
- as an episode `corrected` in the mail's scope (MEM-003)
- as feedback on the call and as a personal eval case (MSC-006, MSC-007)
- as an example of `mail.triage` in the mail's scope (TUN-004)

The mail's pending mailbox proposals SHALL be replaced by those of the new category. Applied actions SHALL
stay; a user puts them back from the receipt (ACT-011).

#### Scenario: MTR-008.a A corrected category
- **GIVEN** a mail from `news@shop.example` triaged `noise` by a local model, with pending proposals to mark it read and move it to the noise folder
- **WHEN** `alex` sets its category to `action`
- **THEN** the mail's scope SHALL get an episode `corrected` naming the mail, the call SHALL record `disagree` by `alex`, a personal eval case SHALL hold `action`, the scope SHALL have an example of `mail.triage` with that sender, the mail's subject and `action`, the two proposals SHALL be `rejected`, and the proposals of `action` SHALL be pending

### Requirement: MTR-010 Todos from action mail
After a mail is categorised `action`, `mail-sweep` SHALL call `mail.extract_actions` (declared by the `mail` module, profile `identifiers_and_entities`, default policy) with the mail's summary (MTR-002) and the scope's context, and request each todo it returns (0 to 3) as `todo.create` following up the mail (TDO-003), with the answer's reason. With none, the mail SHALL keep `No todo:` and the reason. Its synthetic eval set SHALL hold at least 12 cases, 3 needing no todo.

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
- **THEN** no `todo.create` SHALL be requested, and the mail SHALL keep `the payment is collected automatically` as the reason it has no todo

### Requirement: MTR-015 Mail triage is tunable
`mail.triage` SHALL declare tuning (TUN-001) of its category: `action` with default `Balanced` and `noise`
with default `Strict`, both falling back to `fyi`. An example SHALL carry the sender, the subject and the
category, and the sender is the `from` address. A mail that got its fallback SHALL get the mailbox actions of
`fyi` (MTR-006).

#### Scenario: MTR-015.a Mail triage is tunable
- **GIVEN** the scope `Household` with the mail module and no tuning setting
- **WHEN** the tuning of `mail.triage` in `Household` is read
- **THEN** it SHALL hold `Action` at `Balanced` and `Noise` at `Strict`, both `default`

#### Scenario: MTR-015.b A strict noise bar
- **GIVEN** `Household` at the defaults, and a fake model that triages a mail from `news@shop.example` `noise` with confidence `0.85`
- **WHEN** `mail-sweep` imports the mail
- **THEN** the mail SHALL be `fyi` with the reason `Not sure enough for noise`, it SHALL keep that the model answered `noise`, and its proposals SHALL be those of `fyi`

### Requirement: MTR-016 Todos from mail are tunable
`mail.extract_actions` SHALL declare tuning (TUN-001) of `todos` as an extraction, named `How todos
are made from mail`. Its choices (TUN-018):
- `Todos from mail`: `Only clear requests` (default) or `Every action mail`, each adding its sentence, or
  `Never`: no call, and the mail keeps `No todo: todos from mail are off`
- `At most per mail`: `1`, `2` (default) or `3`; only that many todos of an answer SHALL be kept, in order

#### Scenario: MTR-016.a Only clear requests by default
- **GIVEN** the scope `Household` with the mail module and no tuning setting
- **WHEN** the tuning of `Household` is read, and the todos of an action mail in `Household` are extracted
- **THEN** it SHALL hold `Todos from mail` at `Only clear requests` and `At most per mail` at `2`, both `default`, and the `mail.extract_actions` request SHALL carry the sentence of `Only clear requests`

#### Scenario: MTR-016.b The todo choice and maximum apply
- **GIVEN** the area `Household` with `At most per mail` at `1`, the area `Garden` with `Todos from mail` at `Never`, and a fake model that extracts 3 todos
- **WHEN** an action mail in `Household` and one in `Garden` are swept
- **THEN** the mail in `Household` SHALL get only the first todo, no `mail.extract_actions` call SHALL be made for the mail in `Garden`, and it SHALL keep `todos from mail are off` as the reason it has no todo

## REMOVED Requirements

### Requirement: MTR-017 Examples from todo corrections
**Reason**: The old server-rendered UI is removed (ADR 0018). The labelling list is part of the old pages.

**Migration**: MTR-025 keeps corrections as examples.

### Requirement: MTR-007 Category on the mail pages
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: The Mail screen's folders (MTR-019 to MTR-024); proposals are decided on Today (ACT-008).

### Requirement: MTR-018 Fewer todos like this
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Not replaced in this change: tuning has no screen yet (TUN-011).

