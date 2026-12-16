## ADDED Requirements

### Requirement: MTR-036 Mail you sent that waits for an answer
Unless `mail.follow_up_days` is `off`, a placed mail only in the sent mailbox SHALL be read by the `mail` module's `mail.awaits_reply` workload with its summary (MTR-002) and scope context. If it asks the recipients for something, with a confidence at or above the threshold, the mail SHALL wait for an answer from the date it was sent, keeping the one-line ask. A waiting call SHALL be tried again later. Its synthetic eval set SHALL hold at least 9 cases, 3 asking nothing.

#### Scenario: MTR-036.a A question waits
- **GIVEN** a connection that sweeps `Sent`, and a fake model that answers that `Claim for the broken window` asks `whether they need the glazier's quote` with confidence `0.9`
- **WHEN** the mail arrives only in `Sent` and `mail-sweep` runs
- **THEN** the mail SHALL wait for an answer since its date, with the ask `whether they need the glazier's quote`, and the `mail.awaits_reply` request SHALL have carried its summary and its scope's context

#### Scenario: MTR-036.b Nothing asked, or unsure
- **GIVEN** a fake model that answers that `Thanks for the help` asks nothing with confidence `0.9`, and that `Next week` asks something with confidence `0.4`
- **WHEN** both arrive only in `Sent` and `mail-sweep` runs
- **THEN** neither SHALL wait for an answer

#### Scenario: MTR-036.c Off reads nothing
- **GIVEN** `mail.follow_up_days` set to `off`
- **WHEN** a mail arrives only in `Sent` and `mail-sweep` runs
- **THEN** no `mail.awaits_reply` call SHALL be made, and the mail SHALL not wait

#### Scenario: MTR-036.d The eval set
- **WHEN** a developer runs the harness for `mail.awaits_reply`
- **THEN** its eval set SHALL be run, with at least 9 synthetic cases of which 3 ask nothing

### Requirement: MTR-037 An answer ends the wait
A mail from `INBOX` of the same connection, dated after a waiting mail, SHALL end its wait as answered when its In-Reply-To or References names that mail's Message-ID, or else when its subject without leading `Re:`, `Fw:`, `Fwd:`, `Antw:` or `Aw:` is that mail's and its sender is one of that mail's recipients. An open follow-up todo of that mail (MTR-038) SHALL then be marked done by the assistant through `todo.done`, undoable, with the reason that an answer came.

#### Scenario: MTR-037.a An answer in the thread
- **GIVEN** the waiting mail `Claim for the broken window` with the Message-ID `<claim-1@example.com>`
- **WHEN** a mail arrives in `INBOX` with `In-Reply-To: <claim-1@example.com>` and `mail-sweep` runs
- **THEN** the wait SHALL have ended as answered by that mail

#### Scenario: MTR-037.b An answer by subject and sender
- **GIVEN** the waiting mail `Parking permit` sent to `permits@example.org`
- **WHEN** a mail from `permits@example.org` with the subject `RE: Parking permit` and no thread headers arrives in `INBOX`, and one from `news@example.org` with the subject `Parking permit`
- **THEN** the wait SHALL have ended as answered by the first, and the second SHALL not have ended it

#### Scenario: MTR-037.c An answer closes the follow-up
- **GIVEN** the waiting mail `Claim for the broken window` with its open todo `Follow up: Claim for the broken window`, and `todo.done` at `act_with_undo`
- **WHEN** an answer in its thread arrives and `mail-sweep` runs, and then a user undoes that action
- **THEN** the todo SHALL first be done with an action whose reason says an answer came, and then open again

#### Scenario: MTR-037.d Mail from before does not count
- **GIVEN** the waiting mail `Parking permit` sent on `2026-12-10` to `permits@example.org`
- **WHEN** a mail from `permits@example.org` with the subject `Parking permit` dated `2026-12-09` is imported by a backfill
- **THEN** the mail SHALL still wait

### Requirement: MTR-038 No answer, a follow-up todo
When a mail has waited for an answer for `mail.follow_up_days` days (`3`, `5`, `7` or `14`; default `5`) since it was sent, `mail-sweep` SHALL request `todo.create` titled `Follow up: <subject>`, due today, following up the mail, with steps that say to read what was asked and to ask again in the user's own mail app. It SHALL do so once per mail, and never while the setting is `off`.

#### Scenario: MTR-038.a Five days without an answer
- **GIVEN** today is `2026-12-15`, the mail `Claim for the broken window` sent on `2026-12-10` waiting for an answer, and `todo.create` at `act_with_undo`
- **WHEN** `mail-sweep` runs, and runs again
- **THEN** there SHALL be one open todo `Follow up: Claim for the broken window` due `2026-12-15` that follows up the mail, and the mail SHALL be under `Needs you`

#### Scenario: MTR-038.b Not yet
- **GIVEN** today is `2026-12-14` and the same mail sent on `2026-12-10`
- **WHEN** `mail-sweep` runs
- **THEN** no follow-up todo SHALL be requested, and the mail SHALL be under `Waiting`

#### Scenario: MTR-038.c The setting decides when
- **GIVEN** today is `2026-12-13`, the same mail sent on `2026-12-10`, and `mail.follow_up_days` set to `3`
- **WHEN** `mail-sweep` runs
- **THEN** the todo `Follow up: Claim for the broken window` SHALL be open

### Requirement: MTR-039 They answered, or no answer needed
A sent mail's row SHALL name its recipient. An opened mail that waits for an answer SHALL say since when and what it asks, and offer `They answered` and `No answer needed`. Each SHALL end the wait, recorded with the user as actor, and SHALL be undoable. `No answer needed` SHALL also record a correction in the mail's scope (MEM-003) naming the mail, so later requests carry it in the scope's context.

#### Scenario: MTR-039.a They answered
- **GIVEN** the waiting mail `Parking permit`
- **WHEN** `alex` ends its wait with `They answered`, and then undoes that
- **THEN** it SHALL first be under `Put away` with an audit record by `user:alex`, and then under `Waiting` again

#### Scenario: MTR-039.b No answer needed
- **GIVEN** the waiting mail `Quote for the spring campaign` in `Business`
- **WHEN** `alex` ends its wait with `No answer needed`
- **THEN** it SHALL be under `Put away`, `Business` SHALL have a correction episode naming the mail, and no follow-up todo SHALL be made for it later

#### Scenario: MTR-039.c On the Mail screen
- **GIVEN** the synthetic world
- **WHEN** a user opens Mail, picks `Waiting`, opens `Parking permit for the new car` and presses `They answered`
- **THEN** the mail SHALL have said what it asked, it SHALL leave the list with a stamped line and Undo, and the count of `Waiting` SHALL drop by one

## MODIFIED Requirements

### Requirement: MTR-021 Three folders
The Mail API SHALL put every placed mail that is not `noise` in one folder: `needs_you` when it has a card on Today (BRF-008) or an open todo that follows it up; else `waiting` when it waits for an answer (MTR-036); else `for_reading` when it is `fyi`, `document`, waiting for triage or `needs review`, and the user has not put it away (MTR-023); else `put_away`. `noise` mail SHALL NOT be listed; the API SHALL return how many mails were `noise` in the last 7 days.

#### Scenario: MTR-021.a Each mail in its folder
- **GIVEN** an `action` mail with an open todo, an `fyi` mail, a `document` mail the user put away, an `action` mail whose todo is done, a `noise` mail, and a sent mail that waits for an answer
- **WHEN** the Mail API lists the folders
- **THEN** the first SHALL be in `needs_you`, the second in `for_reading`, the third and fourth in `put_away`, the fifth in none, the sixth in `waiting`, and the noise count SHALL be 1

#### Scenario: MTR-021.b Narrowed to an area
- **GIVEN** an `fyi` mail in `Household` and one in `Business`
- **WHEN** the Mail API lists `for_reading` for `Business`
- **THEN** it SHALL list only the second, and the counts SHALL count only `Business`

### Requirement: MTR-024 The Mail screen
The app SHALL have a Mail place: one sentence with the counts, the four folders as tabs, rows with sender, date, gist and `On Today` when the mail has a card, and a sentence with the noise count that links to the receipt. An opened mail SHALL offer `Read it, put it away` only in `for_reading`, and `Answer in your mail app`, and SHALL show its todos and question (MTR-030). Its find field SHALL search in mail (SRH-014).

#### Scenario: MTR-024.a Reading and putting away
- **GIVEN** the synthetic world
- **WHEN** a user opens Mail, picks `For reading`, opens `Weekly letter, group 5` and presses `Read it, put it away`
- **THEN** the mail SHALL leave the list with a stamped line and Undo, the count in the sentence SHALL drop by one, and the mail SHALL be listed under `Put away`

#### Scenario: MTR-024.b From a mail to its todo
- **GIVEN** the synthetic world
- **WHEN** a user opens a mail under `Needs you` that has a todo, and presses `Show me how` on it
- **THEN** the todo SHALL be shown opened inside Mail, with its steps and the mail's subject as the way back, and no `Go to todo` SHALL be shown
