## MODIFIED Requirements

### Requirement: MTR-024 The Mail screen
The app SHALL have a Mail place: one sentence with the counts, the three folders as tabs, rows with sender, date, gist and `On Today` when the mail has a card, and a sentence with the noise count that links to the receipt filtered on Mail. An opened mail SHALL offer `Read it, put it away` only in `for_reading`, and `Answer in your mail app`, and SHALL show its todos and its question (MTR-030). Its find field SHALL search in mail (SRH-014).

#### Scenario: MTR-024.a Reading and putting away
- **GIVEN** the synthetic world
- **WHEN** a user opens Mail, picks `For reading`, opens `Weekly letter, group 5` and presses `Read it, put it away`
- **THEN** the mail SHALL leave the list with a stamped line and Undo, the count in the sentence SHALL drop by one, and the mail SHALL be listed under `Put away`

#### Scenario: MTR-024.b From a mail to its todo
- **GIVEN** the synthetic world
- **WHEN** a user opens a mail under `Needs you` that has a todo, and presses `Show me how` on it
- **THEN** the todo SHALL be shown opened inside Mail, with its steps and the mail's subject as the way back, and no `Go to todo` SHALL be shown

## ADDED Requirements

### Requirement: MTR-030 A mail's todos and its question, on the mail
An opened mail SHALL show every open todo that follows it up, each with `Show me how`, its done button and `Tomorrow`; `Show me how` SHALL open the todo inside Mail (BRF-012), with the mail's subject as the way back. A mail that needs review SHALL ask `Which kind of mail is this?` with `Something to do`, `For reading` and `Nothing, put it away`, which correct its category to `action`, `fyi` or `noise` (MTR-008) and take its card off Today. It SHALL NOT link to a card on Today.

#### Scenario: MTR-030.a A mail's todos, done on the mail
- **GIVEN** a mail under `Needs you` followed up by two open todos
- **WHEN** a user opens the mail and presses the done button of each todo
- **THEN** the mail SHALL have shown both todos, and both todos SHALL be `done`

#### Scenario: MTR-030.b Which kind of mail is this, answered on the mail
- **GIVEN** a mail that needs review, with its card `Which kind of mail is this?` on Today
- **WHEN** a user opens the mail and presses `For reading`
- **THEN** the mail's category SHALL be `fyi`, recorded as a correction (MTR-008), its card SHALL be gone from Today, and the mail SHALL be under `For reading`
