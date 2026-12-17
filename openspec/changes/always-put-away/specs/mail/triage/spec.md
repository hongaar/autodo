## ADDED Requirements

### Requirement: MTR-044 Always put mail like this away
An opened mail in `for_reading` SHALL offer `Always put mail like this away` beside `Put it away`, on one row. It SHALL correct the mail's category to `noise` (MTR-008), so it is kept as an example (MTR-015) and gets the mailbox actions of `noise`, and the screen SHALL say `Put away. I'll put mail like it away too.` with Undo. Undo SHALL give the mail its category back, undo the mailbox actions the press applied and forget the example it stored. A mail not in `for_reading` SHALL be refused.

#### Scenario: MTR-044.a Learned, and undone
- **GIVEN** the `fyi` mail `Weekly letter, group 5` in `INBOX` with no example yet, and `mail.move` at `act_with_undo`
- **WHEN** `alex` presses `Always put mail like this away`, and then Undo
- **THEN** the mail SHALL first be `noise`, in no folder, recorded as a correction, with an example of `mail.triage` holding `noise` and the mail moved to the noise folder, and then it SHALL be `fyi` under `For reading` again, with no example, and the move to the noise folder SHALL be undone

#### Scenario: MTR-044.b On the Mail screen
- **GIVEN** the synthetic world
- **WHEN** a user opens Mail, picks `For reading`, opens `Weekly letter, group 5` and presses `Always put mail like this away`
- **THEN** the mail SHALL leave the list, one stamped line SHALL say `Put away. I'll put mail like it away too.` with Undo, it SHALL not be listed under `Put away`, and pressing Undo SHALL list it under `For reading` again

## MODIFIED Requirements

### Requirement: MTR-024 The Mail screen
The app SHALL have a Mail place: one sentence with the counts, the four folders as tabs, rows with sender, date, gist and `On Today` when the mail has a card, and a sentence with the noise count that links to the receipt. An opened mail SHALL offer `Put it away` (MTR-023) only in `for_reading`, and `Answer in your mail app`, and SHALL show its todos and question (MTR-030). Its find field SHALL search in mail (SRH-014).

#### Scenario: MTR-024.a Reading and putting away
- **GIVEN** the synthetic world
- **WHEN** a user opens Mail, picks `For reading`, opens `Weekly letter, group 5` and presses `Put it away`
- **THEN** the mail SHALL leave the list with a stamped line and Undo, the count in the sentence SHALL drop by one, and the mail SHALL be listed under `Put away`

#### Scenario: MTR-024.b From a mail to its todo
- **GIVEN** the synthetic world
- **WHEN** a user opens a mail under `Needs you` that has a todo, and presses `Show me how` on it
- **THEN** the todo SHALL be shown opened inside Mail, with its steps and the mail's subject as the way back, and no `Go to todo` SHALL be shown

### Requirement: MTR-042 Put all away
A user SHALL be able to put away a list of mails at once, as with putting one away (MTR-023): each mail of the list that is in `for_reading` SHALL move to `put_away`, the others SHALL be skipped, and the answer SHALL name the mails put away. Taking the list back SHALL undo each of them. Under `For reading`, the Mail screen SHALL offer `Put all away` for every mail listed there, with one Undo for all of them.

#### Scenario: MTR-042.a All at once and back
- **GIVEN** the `fyi` mails `Weekly letter, group 5` and `Your parcel is on its way`, and the `action` mail `Renewal 2027` with an open todo
- **WHEN** `alex` puts away the list of all three, and then takes that list back
- **THEN** the answer SHALL name the first two, which SHALL first be in `put_away` with no request to the mailbox tools while the third stays in `needs_you`, and then the first two SHALL be in `for_reading` again

#### Scenario: MTR-042.b Putting all away on the Mail screen
- **GIVEN** the synthetic world
- **WHEN** a user opens Mail, picks `For reading` and presses `Put all 2 away`
- **THEN** the list SHALL be empty, one stamped line SHALL say `2 mails for reading put away.` with one Undo, and pressing Undo SHALL list both mails under `For reading` again
