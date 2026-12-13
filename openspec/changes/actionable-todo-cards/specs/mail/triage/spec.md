## MODIFIED Requirements

### Requirement: MTR-019 Card details from the extraction
For each todo it returns, `mail.extract_actions` SHALL return 1 to 5 steps that say how to get it done, drawn from the mail and the area's facts and rules, and SHALL also be able to return the other card details of TDO-011; `mail-sweep` SHALL pass them to `todo.create` with the todo (MTR-010). Details that do not match the schema SHALL be left out, and the todo SHALL still be requested. The eval set SHALL hold at least 3 cases with details.

#### Scenario: MTR-019.a Card details come with the todo
- **GIVEN** a fake model that triages a mail as `action` and extracts the todo `Sign the daycare renewal` with the why line `Due Friday. Sign it in the parent portal.`, two steps and the done words `I've signed it`
- **WHEN** `mail-sweep` runs
- **THEN** the todo SHALL carry that why line, those steps and those done words

#### Scenario: MTR-019.b A bad detail is left out
- **GIVEN** a fake model that extracts a todo with the link `javascript:alert(1)`
- **WHEN** `mail-sweep` runs
- **THEN** the todo SHALL be requested without the link

#### Scenario: MTR-019.c Steps are asked for every todo
- **WHEN** the output schema of `mail.extract_actions` is read
- **THEN** each todo SHALL require its details, and the details SHALL require 1 to 5 steps

### Requirement: MTR-022 A mail, opened
The Mail API SHALL return for one mail: sender, date, subject, area, the gist when there is one, the card on Today if any with its id and title, its text for reading (MIN-014, never as HTML), its attachments each with the paper it was filed as (MTR-011) if any, and where it was put and why: its scope, the labels and folder the mailbox tools applied, and the triage reason. It SHALL give a reply address and subject that start a reply in the user's own mail app.

#### Scenario: MTR-022.a Opened with a card and a paper
- **GIVEN** the `action` mail `Renewal 2027` from `info@example.com` with an open todo and the attachment `Renewal-2027.pdf` filed as a paper
- **WHEN** a user opens it
- **THEN** the answer SHALL hold the gist, the card, the text for reading, the attachment with a link to its paper, the scope, the labels, the triage reason, and the reply address `info@example.com` with the subject `Re: Renewal 2027`

#### Scenario: MTR-022.b No gist, no gist line
- **GIVEN** a mail `Your bill for November` that was triaged without a gist
- **WHEN** a user opens it
- **THEN** the answer SHALL hold no gist

### Requirement: MTR-024 The Mail screen
The app SHALL have a Mail place: one sentence with the counts, the three folders as tabs, rows with sender, date, gist and `On Today` when the mail has a card, and a sentence with the noise count that links to the receipt filtered on Mail. An opened mail SHALL offer `Read it, put it away` only in `for_reading`, and `Answer in your mail app`. An opened mail with a todo SHALL link to that todo's card, opened on Today, with `Go to todo`. Its find field SHALL search in mail (SRH-014).

#### Scenario: MTR-024.a Reading and putting away
- **GIVEN** the synthetic world
- **WHEN** a user opens Mail, picks `For reading`, opens `Weekly letter, group 5` and presses `Read it, put it away`
- **THEN** the mail SHALL leave the list with a stamped line and Undo, the count in the sentence SHALL drop by one, and the mail SHALL be listed under `Put away`

#### Scenario: MTR-024.b From a mail to its todo
- **GIVEN** the synthetic world
- **WHEN** a user opens a mail under `Needs you` that has a todo, and presses `Go to todo`
- **THEN** Today SHALL be shown with that todo's card opened
