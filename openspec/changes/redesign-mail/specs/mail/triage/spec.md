## ADDED Requirements

### Requirement: MTR-020 A mail in one line
A `mail.triage` answer SHALL also hold a gist: one sentence of at most 160 characters, in the instance language (LNG-003), that says what the mail is about for the person. The gist SHALL be kept with the mail and SHALL NOT be sent to any model again. A mail triaged without a gist, or before this change, SHALL use its subject in its place.

#### Scenario: MTR-020.a The gist is kept
- **GIVEN** a fake model that triages `Weekly letter, group 5` as `fyi` with the gist `The museum trip is on 17 December, and Friday is a short day.`
- **WHEN** `mail-sweep` runs
- **THEN** the mail SHALL keep that gist

#### Scenario: MTR-020.b No gist, the subject
- **GIVEN** a mail triaged before gists existed, with the subject `Your bill for November`
- **WHEN** the Mail API lists it
- **THEN** its line SHALL be `Your bill for November`

### Requirement: MTR-021 Three folders
The Mail API SHALL put every placed mail that is not `noise` in one folder: `needs_you` when it has a card on Today (BRF-008) or an open todo that follows it up; else `for_reading` when it is `fyi`, `document`, waiting for triage or `needs review`, and the user has not put it away (MTR-023); else `put_away`. `noise` mail SHALL NOT be listed; the API SHALL return how many mails were `noise` in the last 7 days.

#### Scenario: MTR-021.a Each mail in its folder
- **GIVEN** an `action` mail with an open todo, an `fyi` mail, a `document` mail the user put away, an `action` mail whose todo is done, and a `noise` mail
- **WHEN** the Mail API lists the folders
- **THEN** the first SHALL be in `needs_you`, the second in `for_reading`, the third and fourth in `put_away`, the fifth in none, and the noise count SHALL be 1

#### Scenario: MTR-021.b Narrowed to an area
- **GIVEN** an `fyi` mail in `Household` and one in `Business`
- **WHEN** the Mail API lists `for_reading` for `Business`
- **THEN** it SHALL list only the second, and the counts SHALL count only `Business`

### Requirement: MTR-022 A mail, opened
The Mail API SHALL return for one mail: sender, date, subject, area, the gist, the card on Today if any, its text as on its page (MIN-008, never as HTML), its attachments each with the paper it was filed as (MTR-011) if any, and where it was put and why: its scope, the labels and folder the mailbox tools applied, and the triage reason. It SHALL give a reply address and subject that start a reply in the user's own mail app.

#### Scenario: MTR-022.a Opened with a card and a paper
- **GIVEN** the `action` mail `Renewal 2027` from `info@example.com` with an open todo and the attachment `Renewal-2027.pdf` filed as a paper
- **WHEN** a user opens it
- **THEN** the answer SHALL hold the gist, the card, the text, the attachment with a link to its paper, the scope, the labels, the triage reason, and the reply address `info@example.com` with the subject `Re: Renewal 2027`

### Requirement: MTR-023 Read it, put it away
A user SHALL be able to put away a mail in `for_reading`, which SHALL move it to `put_away`, change nothing in the mailbox, be recorded with the user as actor, and be undoable. A mail in `needs_you` SHALL NOT be put away from Mail; the request SHALL be refused as `has_card`.

#### Scenario: MTR-023.a Put away and back
- **GIVEN** the `fyi` mail `Weekly letter, group 5`
- **WHEN** `alex` puts it away, and then undoes that
- **THEN** it SHALL first be in `put_away`, with no request to the mailbox tools, and then in `for_reading` again

#### Scenario: MTR-023.b A mail with a card stays
- **GIVEN** the `action` mail `Renewal 2027` with an open todo
- **WHEN** a request puts it away
- **THEN** it SHALL be refused as `has_card`, and the mail SHALL stay in `needs_you`

### Requirement: MTR-024 The Mail screen
The new frontend SHALL have a Mail place: one sentence with the counts, the three folders as tabs, rows with sender, date, gist and `On Today` when the mail has a card, and a sentence with the noise count that links to the receipt filtered on Mail. An opened mail SHALL offer `Read it, put it away` only in `for_reading`, and `Answer in your mail app`. Its find field SHALL search in mail (SRH-014).

#### Scenario: MTR-024.a Reading and putting away
- **GIVEN** the synthetic world
- **WHEN** a user opens Mail, picks `For reading`, opens `Weekly letter, group 5` and presses `Read it, put it away`
- **THEN** the mail SHALL leave the list with a stamped line and Undo, the count in the sentence SHALL drop by one, and the mail SHALL be listed under `Put away`
