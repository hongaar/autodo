# mail/triage Specification

## Purpose

Sorting each new inbox mail into a scope and one of `noise`, `fyi`, `action` or `document` with the
`mail.triage` workload, what an unsure or waiting answer does, and which mailbox tool requests each category
leads to when tidying is on. Shown and corrected on the Mail pages.

## Requirements

### Requirement: MTR-001 New mail is placed and triaged
After a sweep imports a message, the same `mail-sweep` run SHALL place it with `scope.assign` (SCP-007), starting from the connection's default scope, and then triage it with `mail.triage` into one of `noise`, `fyi`, `action` or `document`, with a confidence and a one-line reason. The triage request SHALL carry the scope's effective context. A mail SHALL be triaged once.

#### Scenario: MTR-001.a A new mail is placed and triaged
- **GIVEN** the scopes `Household` and `Example BV`, a connection with default scope `Household`, and a fake model that places the next mail in `Example BV` with confidence `0.9` and triages it `action` with confidence `0.9` and the reason `asks for a signed quote`
- **WHEN** `mail-sweep` imports the mail
- **THEN** the mail SHALL belong to `Example BV` with the category `action` and that reason, and its triage request SHALL have carried the effective context of `Example BV`

#### Scenario: MTR-001.b Triaged once
- **GIVEN** a triaged mail
- **WHEN** `mail-sweep` runs again, and the same message arrives in `Sent`
- **THEN** no further `scope.assign` or `mail.triage` call SHALL be made for it

### Requirement: MTR-002 What the models are sent
The `scope.assign` and `mail.triage` requests for a mail SHALL carry only its sender, recipients, cc, subject, date, attachment names and types, and the first 2000 characters of its text (HTML as text, MIN-008). They SHALL NOT carry the raw message, HTML or attachment contents. Redaction (RED) and the egress log (LLM-009) SHALL apply as for every call.

#### Scenario: MTR-002.a The request is the summary only
- **GIVEN** a mail with an HTML part holding the link `https://tracker.example.com/p.gif`, a text of 5000 characters and the attachment `invoice-2027-001.pdf`
- **WHEN** it is triaged
- **THEN** the request SHALL hold the first 2000 characters of the text and the attachment's name and type, and SHALL NOT hold any HTML markup, the rest of the text or the attachment's bytes

### Requirement: MTR-003 The mail.triage workload
The `mail.triage` workload SHALL be declared by the `mail` module (LLM-001) and sent to the chosen model (LLM-020). It SHALL ship a synthetic eval set covering every category, for the developer harness (MSC-005).

#### Scenario: MTR-003.a The workload is declared
- **WHEN** the workloads are listed
- **THEN** `mail.triage` SHALL be there with its input and output schema

#### Scenario: MTR-003.b The eval set covers every category
- **WHEN** a developer runs the harness for `mail.triage`
- **THEN** its eval set SHALL be run, and it SHALL hold at least 3 synthetic cases of each of `noise`, `fyi`, `action` and `document`

### Requirement: MTR-004 Unsure or waiting triage changes nothing
An answer below the threshold, an invalid category or a waiting call SHALL leave the mail without a category, marked `needs review` with the reason, and SHALL NOT lead to any mailbox action. A waiting call SHALL be tried again on a later run. A user MAY set the category by hand.

#### Scenario: MTR-004.a Low confidence
- **GIVEN** a fake model that triages a mail `noise` with confidence `0.5`
- **WHEN** the mail is imported
- **THEN** the mail SHALL have no category, be marked `needs review` with `low confidence`, and no mailbox action SHALL be proposed or applied for it

#### Scenario: MTR-004.b No model reachable yet
- **GIVEN** no reachable model that the policy allows
- **WHEN** a mail is imported, and a model becomes reachable before the next run
- **THEN** the first run SHALL leave the mail `needs review` with the waiting reason, and the next run SHALL triage it

### Requirement: MTR-005 Which mail is triaged
Only mail imported from `INBOX` SHALL be categorised; mail only in the sent mailbox SHALL be placed but not categorised. Backfilled mail SHALL be placed and categorised, and SHALL get mailbox actions only when the backfill was confirmed with `Also tidy these`. One run SHALL triage at most 50 mails per connection, oldest first; the rest SHALL wait for the next run.

#### Scenario: MTR-005.a Sent mail is only placed
- **GIVEN** a connection that sweeps `Sent`
- **WHEN** a message arrives only in `Sent`
- **THEN** it SHALL be placed by `scope.assign`, and no `mail.triage` call SHALL be made for it

#### Scenario: MTR-005.b Backfill is tidied only when asked
- **GIVEN** a connection with mailbox actions on
- **WHEN** a backfill of 12 messages is confirmed without `Also tidy these`, and later another backfill of 3 messages is confirmed with it
- **THEN** all 15 SHALL be triaged, no mailbox action SHALL be proposed for the 12, and mailbox actions SHALL be proposed for the 3

#### Scenario: MTR-005.c At most 50 per run
- **GIVEN** 70 new messages in `INBOX`
- **WHEN** `mail-sweep` runs twice
- **THEN** the first run SHALL triage the 50 oldest and its message SHALL say `20 waiting for triage`, and the second run SHALL triage the other 20

### Requirement: MTR-006 The end state of each category
When mailbox actions are on (CON-012), a categorised `INBOX` mail SHALL lead to requests of the mailbox tools (MBX) for its scope, under that scope's autonomy (AUT-013): `noise`: `Noise` label, mark read, move to the completed folder; `fyi`: scope label; `action`: scope label and `Action` label; `document`: scope label and `Document` label. Mail that is not `noise` SHALL stay in `INBOX`, read or unread as it is, until it is put away (MTR-012, MTR-023).

#### Scenario: MTR-006.a Noise
- **GIVEN** mailbox actions on, `mail.mark_read` and `mail.move` at `act_with_undo` in `Household`
- **WHEN** a mail in `Household` is triaged `noise`
- **THEN** it SHALL be marked read and moved to the completed folder, and both actions SHALL be in the action log with the triage reason

#### Scenario: MTR-006.b FYI and document
- **GIVEN** mailbox actions on and every mailbox tool at `suggest` in `Household`
- **WHEN** a mail in `Household` is triaged `fyi`, and another `document`
- **THEN** the first SHALL have a proposal for the label `Household`, the second the same plus one for the label `Document`, and neither a proposal to mark it read or move it

#### Scenario: MTR-006.c Action stays in the inbox
- **GIVEN** mailbox actions on and every mailbox tool at `act_with_undo` in `Example BV`
- **WHEN** a mail in `Example BV` is triaged `action`
- **THEN** it SHALL get the labels `Example BV` and `Action`, stay unread and stay in `INBOX`

#### Scenario: MTR-006.d Mailbox actions off
- **GIVEN** a connection with mailbox actions off
- **WHEN** a mail is triaged
- **THEN** it SHALL get a category, and no mailbox action SHALL be proposed or applied

### Requirement: MTR-008 Correcting the category
A user SHALL be able to change a mail's category. The change SHALL be recorded:
- as an episode `corrected` in the mail's scope (MEM-003)
- as an example of `mail.triage` in the mail's scope (TUN-004)

The mail's pending mailbox proposals SHALL be replaced by those of the new category. Applied actions SHALL
stay; a user puts them back from the receipt (ACT-011).

#### Scenario: MTR-008.a A corrected category
- **GIVEN** a mail from `news@shop.example` triaged `noise` by a local model, with pending proposals to mark it read and move it to the completed folder
- **WHEN** `alex` sets its category to `action`
- **THEN** the mail's scope SHALL get an episode `corrected` naming the mail, the scope SHALL have an example of `mail.triage` with that sender, the mail's subject and `action`, the two proposals SHALL be `rejected`, and the proposals of `action` SHALL be pending

### Requirement: MTR-009 The run message
The `mail-sweep` run message SHALL add, per connection, how many mails were triaged, how many wait for triage, and how many mailbox actions were applied, proposed and failed, leaving out counts of zero.

#### Scenario: MTR-009.a Counts in the run message
- **GIVEN** a connection `imap-test` with mailbox actions on, `mail.mark_read` at `act_with_undo` and `mail.label` and `mail.move` at `suggest`
- **WHEN** a run imports and triages 2 `noise` mails
- **THEN** the run message SHALL be `imap-test: 2 new, 2 triaged, 2 actions applied, 4 proposed`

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

### Requirement: MTR-011 Filing mail

After a mail is categorised `fyi`, `action` or `document`, each PDF, JPEG or PNG attachment of it SHALL be requested as `archive.file` (ARC-002), read by OCR when it has no text (ARC-010), and a `document` mail without one SHALL have its text filed instead. Other attachments of a `document` mail SHALL be filed without text, but images shown in its body never. `noise` mail and mail only placed (MTR-005) SHALL not be filed. A waiting extraction SHALL be tried again on a later run.

#### Scenario: MTR-011.a A document mail with an invoice
- **GIVEN** a mail `Your invoice` with a PDF attachment, triaged `document`, and `archive.file` at `act_with_undo`
- **WHEN** `mail-sweep` runs
- **THEN** one document SHALL be filed from the attachment, with a `filed_from` link to the mail

#### Scenario: MTR-011.b Noise is not filed
- **GIVEN** a mail with a PDF attachment, triaged `noise`
- **WHEN** `mail-sweep` runs
- **THEN** no document SHALL be filed

#### Scenario: MTR-011.c An image attachment is filed with its OCR text
- **GIVEN** a mail triaged `fyi` with a PNG of a synthetic receipt
- **WHEN** `mail-sweep` runs
- **THEN** one document SHALL be filed from the PNG, and the model's input SHALL hold the receipt's text

#### Scenario: MTR-011.d Logos in the body are not papers
- **GIVEN** a mail `Your receipt` with no attachment but two PNG logos shown in its body, triaged `document`
- **WHEN** `mail-sweep` runs
- **THEN** one document SHALL be filed, from the mail's text, and none from the logos

### Requirement: MTR-012 Followed-up action mail is completed
When tidying is on (CON-012) and closing a todo puts the mail it follows up in `put_away` (MTR-021), the assistant SHALL request `mail.mark_read` and `mail.move` to the completed folder for it, under its scope's autonomy. Reopening a todo SHALL not move the mail back.

#### Scenario: MTR-012.a The last todo is done
- **GIVEN** an action mail in `INBOX` with two open todos, tidying on, and `mail.mark_read` and `mail.move` at `act_with_undo`
- **WHEN** `alex` marks the first todo done, and then the second
- **THEN** the mail SHALL stay unread in `INBOX` after the first, and be read in the completed folder after the second

#### Scenario: MTR-012.b A mail for reading with a todo
- **GIVEN** two `fyi` mails in `INBOX`, each with one open todo, tidying on, and `mail.mark_read` and `mail.move` at `act_with_undo`
- **WHEN** `alex` marks the todo of the first done, and turns down the todo of the second
- **THEN** the first mail SHALL be read in the completed folder, and the second SHALL be under `For reading` and still in `INBOX`

### Requirement: MTR-013 A mail moved back is a correction
When a sweep finds in `INBOX` a mail that an applied `mail.move` of the assistant had moved out of it, an episode `corrected` SHALL be recorded in its scope naming the mail and the move (MEM-003), and no mailbox action SHALL be requested for that mail again.

#### Scenario: MTR-013.a Moved back from the noise folder
- **GIVEN** a mail triaged `noise` and moved to the completed folder by an applied `mail.move`
- **WHEN** a user moves it back to `INBOX` in another mail app, and `mail-sweep` runs
- **THEN** its scope SHALL get an episode `corrected` naming the mail, the mail SHALL be imported once only, and no new action SHALL be requested for it

#### Scenario: MTR-013.b Moved back after the user put it away
- **GIVEN** an `fyi` mail that `alex` put away, which moved it to the completed folder (MTR-063)
- **WHEN** a user moves it back to `INBOX` in another mail app, and `mail-sweep` runs
- **THEN** no episode `corrected` SHALL be recorded, and no new action SHALL be requested for it

### Requirement: MTR-014 Statements from mail
When a mail is filed (MTR-011), each attachment that a statement source reads as a statement (CAMT.053, SCM-001; MT940, SMT-001) SHALL be requested as `ledger.import_statement` (LED-014) in the mail's scope. Attachments that no statement source reads SHALL be left to MTR-011 alone. `noise` mail and mail only placed (MTR-005) SHALL not be imported from.

#### Scenario: MTR-014.a A statement attached to mail is imported
- **GIVEN** a mail `Your statement` in `Household`, triaged `fyi`, with a CAMT.053 attachment of 2 entries for an unknown account and a second XML attachment that is not a statement
- **WHEN** `mail-sweep` runs
- **THEN** the account SHALL be created in `Household` with 2 transactions, and the other XML attachment SHALL not be imported

#### Scenario: MTR-014.b Noise is not imported
- **GIVEN** a mail with a CAMT.053 attachment, triaged `noise`
- **WHEN** `mail-sweep` runs
- **THEN** no transaction SHALL be imported

#### Scenario: MTR-014.c An MT940 statement attached to mail is imported
- **GIVEN** a mail in `Household`, triaged `fyi`, with an MT940 attachment `statement.sta` of 2 entries for an unknown account and a text attachment `notes.txt` that is not a statement
- **WHEN** `mail-sweep` runs
- **THEN** the account SHALL be created in `Household` with 2 transactions, and `notes.txt` SHALL not be imported

### Requirement: MTR-015 Mail triage is tunable
`mail.triage` SHALL declare tuning (TUN-001) of its category: a bar on `action` at `Balanced` and on `noise`
at `Strict`, both falling back to `fyi`, each with a reason sentence (TUN-003) that names no category. An example SHALL carry the sender, the subject and the category, and the sender is the
`from` address. A mail that got its fallback SHALL get the mailbox actions of `fyi` (MTR-006).

#### Scenario: MTR-015.a Mail triage is tunable
- **GIVEN** the scope `Household` with the mail module
- **WHEN** the tuning of `mail.triage` is read
- **THEN** it SHALL hold a bar on `action` at `Balanced` and on `noise` at `Strict`, both falling back to `fyi`

#### Scenario: MTR-015.b A strict noise bar
- **GIVEN** a fake model that triages a mail from `news@shop.example` `noise` with confidence `0.85`
- **WHEN** `mail-sweep` imports the mail
- **THEN** the mail SHALL be `fyi` with the reason `I'm not sure this mail can go unread.`, it SHALL keep that the model answered `noise`, and its proposals SHALL be those of `fyi`

#### Scenario: MTR-015.c A balanced action bar, in Dutch
- **GIVEN** an instance whose language is Dutch, and a fake model that triages a mail `action` with confidence `0.75`
- **WHEN** `mail-sweep` imports the mail
- **THEN** the mail SHALL be `fyi` with the reason `Ik weet niet zeker of deze mail iets van je vraagt.`, and it SHALL keep that the model answered `action`

### Requirement: MTR-016 Todos from mail are tunable
`mail.extract_actions` SHALL declare tuning (TUN-001) of `todos` as an extraction, named `How todos
are made from mail`. Its choices (TUN-018):
- `Todos from mail`: `Only clear requests` (default) or `Every mail that needs you`, each adding its sentence, or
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

#### Scenario: MTR-019.d The done words are asked for
- **WHEN** the instructions and the output schema of `mail.extract_actions` are read
- **THEN** both SHALL name the words of a todo's done button

### Requirement: MTR-020 A mail in one line
A `mail.triage` answer SHALL also hold a gist: one sentence of at most 160 characters, in the instance language (LNG-003), that says what the mail is about for the person. The gist SHALL be kept with the mail and SHALL NOT be sent to any model again. A mail whose triage gave no gist SHALL use its subject in its place.

#### Scenario: MTR-020.a The gist is kept
- **GIVEN** a fake model that triages `Weekly letter, group 5` as `fyi` with the gist `The museum trip is on 17 December, and Friday is a short day.`
- **WHEN** `mail-sweep` runs
- **THEN** the mail SHALL keep that gist

#### Scenario: MTR-020.b No gist, the subject
- **GIVEN** a fake model that triages the mail `Your bill for November` as `fyi` without a gist
- **WHEN** the Mail API lists it
- **THEN** its line SHALL be `Your bill for November`

### Requirement: MTR-021 Three folders
The Mail API SHALL put every placed mail that is not `noise` in one folder: `needs_you` when it has a card on Today (BRF-008) or an open todo that follows it up; else `waiting` when it waits for an answer (MTR-036); else `for_reading` when it is `fyi`, `document`, waiting for triage or `needs review`, not put away (MTR-023) and without a done todo; else `put_away`. `noise` mail SHALL NOT be listed; the API SHALL return how many mails were `noise` in the last 7 days.

#### Scenario: MTR-021.a Each mail in its folder
- **GIVEN** an `action` mail with an open todo, an `fyi` mail, a `document` mail the user put away, an `action` mail whose todo is done, a `noise` mail, and a sent mail that waits for an answer
- **WHEN** the Mail API lists the folders
- **THEN** the first SHALL be in `needs_you`, the second in `for_reading`, the third and fourth in `put_away`, the fifth in none, the sixth in `waiting`, and the noise count SHALL be 1

#### Scenario: MTR-021.b Narrowed to an area
- **GIVEN** an `fyi` mail in `Household` and one in `Business`
- **WHEN** the Mail API lists `for_reading` for `Business`
- **THEN** it SHALL list only the second, and the counts SHALL count only `Business`

#### Scenario: MTR-021.c Put away once its todos are done
- **GIVEN** an `fyi` mail with two open todos, and an `fyi` mail with one open todo
- **WHEN** `alex` completes one todo of the first mail, then its other todo, then reopens that one, and turns down the todo of the second mail
- **THEN** the first mail SHALL be in `needs_you`, then in `put_away`, then in `needs_you` again, and the second mail SHALL be in `for_reading`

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

### Requirement: MTR-023 Read it, put it away
A user SHALL be able to put away a mail in `for_reading`, which SHALL move it to `put_away`, be recorded with the user as actor, and be undoable. The mailbox SHALL follow (MTR-063). A mail in `needs_you` SHALL NOT be put away from Mail; the request SHALL be refused as `has_card`.

#### Scenario: MTR-023.a Put away and back
- **GIVEN** the unread `fyi` mail `Weekly letter, group 5` in `INBOX`, tidying on, and every mailbox tool at `suggest`
- **WHEN** `alex` puts it away, and then undoes that
- **THEN** it SHALL first be in `put_away` and read in the completed folder, with both actions applied by `user:alex` and no proposal, and then in `for_reading` again and unread in `INBOX`

#### Scenario: MTR-023.b A mail with a card stays
- **GIVEN** the `action` mail `Renewal 2027` with an open todo
- **WHEN** a request puts it away
- **THEN** it SHALL be refused as `has_card`, and the mail SHALL stay in `needs_you`

### Requirement: MTR-024 The Mail screen
The app SHALL have a Mail place: one sentence with the counts, the four folders as tabs, rows with sender, date, gist and `On Today` when the mail has a card, and a sentence with the noise count that links to the receipt. An opened mail SHALL offer `Put it away` (MTR-023) only in `for_reading`, and a way to answer it (MTR-058), and SHALL show its todos and question (MTR-030). Its find field SHALL search in mail (SRH-014).

#### Scenario: MTR-024.a Reading and putting away
- **GIVEN** the synthetic world
- **WHEN** a user opens Mail, picks `For reading`, opens `Weekly letter, group 5` and presses `Put it away`
- **THEN** the mail SHALL leave the list with a stamped line and Undo, the count in the sentence SHALL drop by one, and the mail SHALL be listed under `Put away`

#### Scenario: MTR-024.b From a mail to its todo
- **GIVEN** the synthetic world
- **WHEN** a user opens a mail under `Needs you` that has a todo, and presses the todo's card
- **THEN** the todo SHALL be shown opened inside Mail, with its steps and `Back to the mail` as the way back, and no `Go to todo` SHALL be shown

### Requirement: MTR-025 Todo corrections become examples
An example of `mail.extract_actions` SHALL carry the mail's sender (its `from` address), its subject and the
titles of its todos that stand. Dismissing a todo from mail as `Not something to do`, `Wrong details` or
without a reason, or editing its title (TDO-005), SHALL store the example of its mail (TUN-004). Undoing such a
dismissal SHALL store the example of what stands for its mail again.

#### Scenario: MTR-025.a A dismissed todo becomes an example
- **GIVEN** the todo `Check the new terms` made from a mail from `news@example.org` with the subject `Our terms are changing` in `Household`
- **WHEN** `alex` dismisses it as `Not something to do`, and the todos of a later action mail from `news@example.org` are extracted
- **THEN** `Household` SHALL have an example of `mail.extract_actions` with `news@example.org`, `Our terms are changing` and `None`, and the later request SHALL carry it

#### Scenario: MTR-025.b Undoing the dismissal puts the example back
- **GIVEN** that dismissed todo and its example with `None`
- **WHEN** `alex` presses Undo on its line
- **THEN** the todo SHALL be open again, and the example of its mail SHALL hold `Check the new terms`

### Requirement: MTR-026 Opening a mail at its web mail
When a mail's connection has a web mail (CON-022), the Mail API SHALL give the name of that web mail and the address that finds the mail there: for `Proton Mail` by the second it arrived, for `Gmail` by its Message-ID and the connection's user. Without a web mail, or without what the address needs, it SHALL give none.

#### Scenario: MTR-026.a Opened in Proton Mail
- **GIVEN** a mail that arrived on `2026-12-09` at `07:30:15` UTC, from a connection whose web mail is `Proton Mail`
- **WHEN** a user opens it
- **THEN** the answer SHALL name `Proton Mail` with the address `https://mail.proton.me/u/0/all-mail#begin=1796801414&end=1796801416`

#### Scenario: MTR-026.b Opened in Gmail
- **GIVEN** a mail with the Message-ID `<m1@example.com>` from a connection with user `alex@example.com` whose web mail is `Gmail`
- **WHEN** a user opens it
- **THEN** the answer SHALL name `Gmail` with the address `https://mail.google.com/mail/?authuser=alex%40example.com#search/rfc822msgid%3Am1%40example.com`

#### Scenario: MTR-026.c No web mail, no address
- **GIVEN** a mail from a connection without a web mail, and a mail without a Message-ID from a `Gmail` connection
- **WHEN** a user opens each
- **THEN** neither answer SHALL hold a web mail address

### Requirement: MTR-058 Answering a mail
An opened mail, and an opened todo that follows up a mail, SHALL offer `Answer in <web mail>`, which finds the mail there, when the API gives that address, and otherwise `Answer in your mail app`, which starts a new message to its sender.

#### Scenario: MTR-058.a Answering at the web mail
- **GIVEN** a mail whose address at `Proton Mail` the API gives, and a todo that follows it up
- **WHEN** a user opens each
- **THEN** each SHALL offer `Answer in Proton Mail` with that address, and no `Answer in your mail app`

#### Scenario: MTR-058.b Answering without a web mail
- **GIVEN** a mail without a web mail address, and a todo that follows it up
- **WHEN** a user opens each
- **THEN** each SHALL offer `Answer in your mail app`, a new message to the sender with the subject after `Re:`

### Requirement: MTR-027 An opened mail reads well
An opened mail SHALL show its text for reading as headings, paragraphs, lists and labels with their values. A link SHALL show its own words with an outbound mark, name its site when pointed at, and open in a new tab without telling the site where it came from. It SHALL show `In short` only when the mail has a gist, and `Open in <web mail>` when the API gives that address. Nothing in it SHALL scroll sideways.

#### Scenario: MTR-027.a A shop's mail, readable
- **GIVEN** the synthetic world and a shop's mail `Your parcel is on its way` with no gist, long tracking links and labels with values, from a `Proton Mail` connection
- **WHEN** a user opens it at 390×844 and at 1280×800
- **THEN** it SHALL show no `In short`, the links by their own words, the labels with their values and `Open in Proton Mail`, and the opened mail SHALL NOT scroll sideways

### Requirement: MTR-028 Moving a mail to another area
The Mail API SHALL move a mail to another area (SCP-006), undoable. Its pending mailbox proposals SHALL be rejected, and when mailbox actions are on (CON-012) the proposals of its category in the new area SHALL be requested under that area's autonomy (MTR-006). Mailbox actions already applied SHALL stay; a user puts them back from the receipt (ACT-011).

#### Scenario: MTR-028.a Mailbox proposals follow the area
- **GIVEN** mailbox actions on, a mail in `Household` triaged `document` with an applied label `Household` and a pending proposal for the label `Document`, and every mailbox tool at `suggest` in `Example BV`
- **WHEN** `alex` moves it to `Example BV`
- **THEN** the pending proposal SHALL be `rejected`, proposals for the labels `Example BV` and `Document` SHALL be pending in `Example BV`, and the applied label `Household` SHALL stay

### Requirement: MTR-029 Move to another area, from the opened mail
With more than one area, an opened mail SHALL offer `Move to another area`: a line naming what goes along (SCP-016) and a button per other area that moves it at once, then a done line with `Undo`.

#### Scenario: MTR-029.a Moving from the opened mail, and undoing it
- **GIVEN** the areas `Household` and `Business`, and the mail `Your travel summary for November` in `Household` with its attachment filed as a paper
- **WHEN** `alex` opens it, presses `Move to another area`, then `Business`, and then `Undo`
- **THEN** the screen SHALL first show `Moved to Business, with its paper.` and the mail and its paper SHALL belong to `Business`, and after `Undo` both SHALL belong to `Household` again

### Requirement: MTR-030 A mail's todos and its question, on the mail
An opened mail SHALL show every open todo that follows it up, each as its Today card (BRF-010); a press on it SHALL open the todo inside Mail (BRF-012), with `Back to the mail` above its title as the way back. A mail that needs review SHALL ask `Which kind of mail is this?` with `Something to do`, `For reading` and `Nothing, put it away`, which correct its category to `action`, `fyi` or `noise` (MTR-008) and take its card off Today. It SHALL NOT link to a card on Today.

#### Scenario: MTR-030.a A mail's todos, done on the mail
- **GIVEN** a mail under `Needs you` followed up by two open todos
- **WHEN** a user opens the mail and presses the done button of each todo
- **THEN** the mail SHALL have shown both todos, and both todos SHALL be `done`

#### Scenario: MTR-030.b Which kind of mail is this, answered on the mail
- **GIVEN** a mail that needs review, with its card `Which kind of mail is this?` on Today
- **WHEN** a user opens the mail and presses `For reading`
- **THEN** the mail's category SHALL be `fyi`, recorded as a correction (MTR-008), its card SHALL be gone from Today, and the mail SHALL be under `For reading`

### Requirement: MTR-031 Events from mail
`mail.extract_actions` SHALL return, next to its todos, the events the mail names (0 to 3): title, date, all day or start and end time, place, and for a change to an earlier event a reference to it, each with a confidence. Relative dates SHALL be read against the mail's date. Each event SHALL be requested as `event.create` (or `event.change`, EVT-005) following up the mail, with the answer's reason; an event and a todo of the same answer MAY link to each other.

#### Scenario: MTR-031.a An event from an info mail
- **GIVEN** a fake model that triages `Parents' evenings` as `info` and extracts the event `Parents' evening` on `2026-12-09` from `16:00` to `16:30` with confidence `0.9`
- **WHEN** `mail-sweep` runs
- **THEN** the event SHALL be `planned` in the mail's area, follow up the mail, and the action SHALL carry the answer's reason

#### Scenario: MTR-031.b A relative date
- **GIVEN** a mail dated `2026-12-03` (a Thursday) and a fake model that answers `next Tuesday` resolved to `2026-12-08`
- **WHEN** `mail-sweep` runs
- **THEN** the event SHALL be on `2026-12-08`

#### Scenario: MTR-031.c An event and its todo
- **GIVEN** a fake model that extracts the event `Museum trip` on `2026-12-17` and the todo `Return the trip form` due `2026-12-15`, linked
- **WHEN** `mail-sweep` runs
- **THEN** both SHALL exist, and the todo SHALL link to the event

### Requirement: MTR-032 Info mail with a date, and the eval set
`mail-sweep` SHALL also call `mail.extract_actions` for a mail triaged `info` whose summary names a date. Its synthetic eval set SHALL gain at least 10 event cases: no event, a relative date, another time zone, a move, a cancellation, in Dutch and in English.

#### Scenario: MTR-032.a An info mail without a date
- **GIVEN** a fake model that triages a newsletter as `info` with a summary that names no date
- **WHEN** `mail-sweep` runs
- **THEN** `mail.extract_actions` SHALL NOT be called for it

#### Scenario: MTR-032.b The eval set covers events
- **WHEN** a developer runs the harness for `mail.extract_actions`
- **THEN** its eval set SHALL hold at least 10 synthetic event cases, among them one with no event and one cancellation

### Requirement: MTR-033 Make a todo from a mail
An opened mail SHALL offer `Make a todo from this` unless it has an open or done todo, its question (BRF-025)
proposes one, or a press on its todo left a line. It SHALL ask `mail.extract_actions` saying a todo is wanted,
whatever MTR-016 says, and make its first todo (else one titled with the subject) as the user. The mail SHALL
become `action` (MTR-008) and an example with that todo, and SHALL not be read for todos again. Undo SHALL
remove the todo and restore category and example.

#### Scenario: MTR-033.a A todo from a mail for reading
- **GIVEN** the mail `Free slots in January` from `garage@example.com` in `Household`, sorted `fyi` without a todo, `Todos from mail` in `Household` at `Never`, and a fake model that extracts `Book the car inspection`
- **WHEN** `alex` opens the mail and presses `Make a todo from this`
- **THEN** the `mail.extract_actions` request SHALL carry the sentence that a todo is wanted, the mail SHALL be followed up by the open todo `Book the car inspection` made by `alex`, the mail SHALL be `action` under `Needs you`, recorded as a correction, and `Household` SHALL have an example of `mail.extract_actions` with `garage@example.com`, `Free slots in January` and `Book the car inspection`

#### Scenario: MTR-033.b Undo
- **GIVEN** that todo, made from the mail
- **WHEN** `alex` presses Undo on its line
- **THEN** the mail SHALL have no open todo, SHALL be `fyi` under `For reading` again, its example SHALL hold `None`, and it SHALL offer `Make a todo from this` again

#### Scenario: MTR-033.c Not for a mail with an open todo
- **GIVEN** the mail `Renewal 2027` followed up by the open todo `Sign the daycare renewal`
- **WHEN** a user opens the mail, and the Mail API is asked to make a todo from it
- **THEN** the mail SHALL NOT offer `Make a todo from this`, and the Mail API SHALL refuse with no new todo

#### Scenario: MTR-033.d Not while its question proposes a todo
- **GIVEN** the mail `Free slots in January` without a todo, and on Today the proposal to add the todo `Book the car inspection` from it
- **WHEN** a user opens the mail, answers `No` there, and the mail is read again
- **THEN** the mail SHALL first NOT offer `Make a todo from this`, and SHALL offer it after the answer

#### Scenario: MTR-033.e Not for a mail whose todo is done
- **GIVEN** the mail `Renewal 2027` followed up by the open todo `Sign the daycare renewal`
- **WHEN** a user marks the todo as done on the opened mail, opens the mail again, and the Mail API is asked to make a todo from it
- **THEN** the mail SHALL show one `To do` section, with the done line and its Undo, SHALL NOT offer `Make a todo from this` either time, and the Mail API SHALL refuse with no new todo

#### Scenario: MTR-033.f A removed todo makes room for another
- **GIVEN** the mail `Renewal 2027` followed up by the open todo `Sign the daycare renewal`
- **WHEN** a user presses `Don't make todos like this` on the todo opened from the mail, and opens the mail again
- **THEN** the mail SHALL first show one `To do` section, with the removed line and its Undo and no `Make a todo from this`, and SHALL offer it when opened again

### Requirement: MTR-034 Which area is this mail for
When `scope.assign` left a mail in its connection's default area unsure (SCP-007.c), the mail is triaged `action` or `document`, it did not come in with a backfill, and there is more than one area, Today SHALL show a question card that asks which area the mail from its sender is for, with the mail's one line as why and every area as an answer, the area it sits in last, each with its area's colour.

#### Scenario: MTR-034.a Asked on Today
- **GIVEN** the areas `Household` and `Example BV`, a connection with default area `Household`, and a fake model that places the next mail in `Example BV` with confidence `0.4` and triages it `action` with confidence `0.9`
- **WHEN** `mail-sweep` imports the mail from `Coworking De Werf <billing@example.com>`
- **THEN** the mail SHALL be in `Household`, and Today SHALL show a question card about `Coworking De Werf` in `Household` with the answers `Example BV` and `Household`, in that order

#### Scenario: MTR-034.b Not asked
- **GIVEN** the setting of MTR-034.a
- **WHEN** a mail is placed with confidence `0.9`, a mail is triaged `fyi`, a mail comes in with a backfill, or the instance has only `Household`
- **THEN** no question card SHALL ask which area it is for

### Requirement: MTR-035 Answering which area a mail is for
An answer of another area SHALL move the mail with its papers and open todos (MTR-028) as the user's placement, and an answer of its own area SHALL keep it there. An answer and `This isn't for me` SHALL clear the mark, so it is not asked again, and record an episode in the area. Undo SHALL put everything back. The opened mail SHALL show the same card (MTR-030).

#### Scenario: MTR-035.a Answered with another area, and undone
- **GIVEN** the question of MTR-034.a, with the mail's attachment filed as a paper and a todo following it up
- **WHEN** `alex` answers `Example BV`, and then presses Undo
- **THEN** the mail, its paper and its todo SHALL first be in `Example BV`, the card SHALL be gone and `Example BV` SHALL have an episode naming the answer; after Undo all three SHALL be in `Household` and the card SHALL be back

#### Scenario: MTR-035.b Kept, dropped, and shown on the mail
- **GIVEN** two mails asked about as in MTR-034.a
- **WHEN** the Mail API opens the first, `alex` answers `Household` for it, and drops the question of the second with `This isn't for me`
- **THEN** the opened mail SHALL have held the card, both mails SHALL stay in `Household`, and neither SHALL be asked about again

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

### Requirement: MTR-040 Bookings in the events of a mail
`mail.extract_actions` SHALL be able to return, for each event (MTR-031), a last day (EVT-013) and what to have at hand (EVT-014), and `mail-sweep` SHALL pass them to `event.create` or `event.change`. A detail that does not match the schema SHALL be left out, and the event SHALL still be requested. The eval set SHALL gain at least 8 booking cases (flights, trains, stays, car hire, deliveries, tickets), in Dutch and in English.

#### Scenario: MTR-040.a A stay from a booking mail
- **GIVEN** a fake model that triages `Booking confirmed` as `info` and extracts the all-day event `Casa Example, Lisbon` from `2026-12-19` to `2026-12-26` with the value `Booking reference` `5531907` and the link `https://stays.example.com/trips` labelled `Open the booking`
- **WHEN** `mail-sweep` runs
- **THEN** the event SHALL run from `2026-12-19` to `2026-12-26`, carry that value and link, and follow up the mail

#### Scenario: MTR-040.b A bad detail is left out
- **GIVEN** a fake model that extracts the event `Washing machine delivery` with the link `javascript:alert(1)` and the value `Tracking code` `EX1234567890`
- **WHEN** `mail-sweep` runs
- **THEN** the event SHALL be requested with the value and without the link

#### Scenario: MTR-040.c The eval set covers bookings
- **WHEN** a developer runs the harness for `mail.extract_actions`
- **THEN** its eval set SHALL hold at least 8 synthetic booking cases, among them a flight, a stay over several days and a delivery with a tracking code, in Dutch and in English

### Requirement: MTR-041 A bill or receipt in the mail's text
A `mail.triage` answer SHALL say whether the mail's own text is a record to keep: a bill, a receipt or an order confirmation. A mail triaged `fyi` or `action` whose text is such a record and that has no PDF, JPEG or PNG attachment SHALL have its text filed as `archive.file` (ARC-002) with a `filed_from` link to the mail, as for a `document` mail (MTR-011). The eval set of `mail.triage` SHALL hold at least 3 such cases and 2 of mail that only mentions an order.

#### Scenario: MTR-041.a An order confirmation in the text
- **GIVEN** a mail `Your order 4471` with no attachment and a fake model that triages it `fyi` with its text as a record, and a fake extraction of a receipt from `Example Shop` for `EUR 649.00`, item `Bosch dishwasher` of kind `appliance`
- **WHEN** `mail-sweep` runs
- **THEN** one document SHALL be filed from the mail's text with a `filed_from` link to the mail, and the subject `Bosch dishwasher` SHALL exist (WRT-002)

#### Scenario: MTR-041.b An attachment goes first
- **GIVEN** a mail triaged `action` with its text as a record and a PDF attachment
- **WHEN** `mail-sweep` runs
- **THEN** one document SHALL be filed, from the attachment

#### Scenario: MTR-041.c Not a record
- **GIVEN** a mail triaged `fyi` whose text is not a record, with no attachment
- **WHEN** `mail-sweep` runs
- **THEN** no document SHALL be filed

### Requirement: MTR-042 Put all away
A user SHALL be able to put away a list of mails at once, as with putting one away (MTR-023): each mail of the list that is in `for_reading` SHALL move to `put_away`, the others SHALL be skipped, and the answer SHALL name the mails put away. Taking the list back SHALL undo each of them. Under `For reading`, the Mail screen SHALL offer `Put all away` for every mail listed there when there are two or more, with one Undo for all of them.

#### Scenario: MTR-042.a All at once and back
- **GIVEN** the `fyi` mails `Weekly letter, group 5` and `Your parcel is on its way`, and the `action` mail `Renewal 2027` with an open todo
- **WHEN** `alex` puts away the list of all three, and then takes that list back
- **THEN** the answer SHALL name the first two, which SHALL first be in `put_away` with no request to the mailbox tools while the third stays in `needs_you`, and then the first two SHALL be in `for_reading` again

#### Scenario: MTR-042.b Putting all away on the Mail screen
- **GIVEN** the synthetic world
- **WHEN** a user opens Mail, picks `For reading` and presses `Put all 2 away`
- **THEN** the list SHALL be empty, one stamped line SHALL say `2 mails for reading put away.` with one Undo, and pressing Undo SHALL list both mails under `For reading` again

### Requirement: MTR-043 A mail's events, on the mail
Below its todos and its question, an opened mail SHALL show `In Calendar`: the events that follow it up and are planned, proposed or cancelled, all day first and then by start, each with its day, time and place. A proposed event SHALL be a Maybe with Keep and Not right (EVT-004), a past one dimmed and a cancelled one struck through. Pressing an event SHALL open it in Calendar, in its week.

#### Scenario: MTR-043.a A mail's events, a Maybe kept on the mail
- **GIVEN** a mail followed up by the planned all-day event `Museum trip` on `2026-12-17`, the proposed event `Christmas dinner at school` on `2026-12-17` from `17:30` to `19:00`, and a dismissed event
- **WHEN** a user opens the mail and presses Keep on `Christmas dinner at school`
- **THEN** the mail SHALL have shown `Museum trip` and then `Christmas dinner at school` as a Maybe, and not the dismissed event, the Maybe SHALL be `planned`, and each event SHALL link to Calendar in its week

### Requirement: MTR-044 Always put mail like this away
An opened mail in `for_reading` SHALL offer `Always put mail like this away` beside `Put it away`, on one row. It SHALL correct the mail's category to `noise` (MTR-008), so it is kept as an example (MTR-015) and gets the mailbox actions of `noise`, and the screen SHALL say `Put away. I'll put mail like it away too.` with Undo. Undo SHALL give the mail its category back, undo the mailbox actions the press applied and forget the example it stored. A mail not in `for_reading` SHALL be refused.

#### Scenario: MTR-044.a Learned, and undone
- **GIVEN** the `fyi` mail `Weekly letter, group 5` in `INBOX` with no example yet, and `mail.move` at `act_with_undo`
- **WHEN** `alex` presses `Always put mail like this away`, and then Undo
- **THEN** the mail SHALL first be `noise`, in no folder, recorded as a correction, with an example of `mail.triage` holding `noise` and the mail moved to the completed folder, and then it SHALL be `fyi` under `For reading` again, with no example, and the move SHALL be undone, so it is in `INBOX`

#### Scenario: MTR-044.b On the Mail screen
- **GIVEN** the synthetic world
- **WHEN** a user opens Mail, picks `For reading`, opens `Weekly letter, group 5` and presses `Always put mail like this away`
- **THEN** the mail SHALL leave the list, one stamped line SHALL say `Put away. I'll put mail like it away too.` with Undo, it SHALL not be listed under `Put away`, and pressing Undo SHALL list it under `For reading` again

### Requirement: MTR-045 A todo that is not on Today yet
A mail's open todo that is not on Today yet, because it comes up later (TDO-006) or is put off (TDO-010), SHALL NOT make its Mail row say `On Today`; the row SHALL say `On Today from <day>` with the day it comes there. The opened mail SHALL show that todo (MTR-030) with the same day, with `Show me how` and its done button, and without `Later`.

#### Scenario: MTR-045.a A todo that comes up later
- **GIVEN** a mail followed up by an open todo due 37 days from today with a lead time of 7 days
- **WHEN** the Mail API lists `needs_you` and opens the mail, and a user presses the todo's done button
- **THEN** the row SHALL NOT be on Today and SHALL be on Today from 30 days from today, the opened mail SHALL hold the todo with that day, and the todo SHALL be `done`

#### Scenario: MTR-045.b A todo put off
- **GIVEN** a mail followed up by an open todo without a due date
- **WHEN** a user puts the todo off until tomorrow, and the Mail API lists `needs_you` and opens the mail
- **THEN** the row SHALL be on Today from tomorrow, and the opened mail SHALL hold the todo with that day

#### Scenario: MTR-045.c Seen in Mail
- **GIVEN** the synthetic world, with `Your tyres are stored with us` followed up by a todo that comes on Today on `2027-03-01`
- **WHEN** a user opens Mail and opens that mail
- **THEN** its row SHALL say `On Today from` with 1 March and not `On Today`, and the opened mail SHALL show the todo with the same words and without `Later`

### Requirement: MTR-046 Links are sent as numbers
The requests of `mail.extract_actions` and `todo.how` SHALL carry a mail's links as a numbered list, at most 40, each with its words and its site, and its attachments with a number. The mail's text in them SHALL hold each link's words and number, and SHALL NOT hold a link's address beyond its site. The answer SHALL be able to give each step a link's or attachment's number, a value to copy, a phone number and a mail address (TDO-013).

#### Scenario: MTR-046.a No address in the request
- **GIVEN** an `action` mail with the link `Sign in` to `https://portal.example.com/login?token=abc123`
- **WHEN** `mail-sweep` extracts its todos
- **THEN** the request SHALL hold link 1 with `Sign in` and `portal.example.com`, and SHALL NOT hold `abc123`

#### Scenario: MTR-046.b The same when steps are written later
- **GIVEN** a todo without steps that follows up that mail
- **WHEN** its card is opened and `todo.how` answers a step with link 1
- **THEN** the request SHALL NOT hold `abc123`, and the step SHALL open `https://portal.example.com/login?token=abc123`

### Requirement: MTR-047 Undo an answer of nothing
After `Nothing, put it away` (MTR-030) a mail is in no folder (MTR-021), so the opened mail SHALL close, and the screen it was opened over SHALL say `Put away. I'll put mail like it away too.` with Undo. Undo SHALL make the mail need review again, undo the mailbox actions the answer applied and forget the example it stored.

#### Scenario: MTR-047.a Nothing, and undone
- **GIVEN** a mail in `INBOX` that needs review, with no example yet, and `mail.move` at `act_with_undo`
- **WHEN** `alex` answers `Nothing, put it away`, and then presses Undo
- **THEN** the mail SHALL first be `noise`, in no folder, with an example of `mail.triage` holding `noise` and the mail moved to the completed folder, and then it SHALL be under `Needs you` with its question and its card on Today again, with no example, and the move SHALL be undone, so it is in `INBOX`

#### Scenario: MTR-047.b Nothing, answered on the opened mail
- **GIVEN** a mail that needs review, opened over Mail or over Today
- **WHEN** a user presses `Nothing, put it away`, and then Undo
- **THEN** the opened mail SHALL close without an error, one stamped line SHALL say `Put away. I'll put mail like it away too.` with Undo, and after Undo the line SHALL be gone and the mail SHALL ask its question again

### Requirement: MTR-048 Put it away from the card
Each mail listed under `For reading` SHALL have `Put it away` on its card, which puts it away as on the opened mail (MTR-023), with the same stamped line and Undo, and without opening the mail. A mail that is open beside the list SHALL stay open when another one is put away. No other folder SHALL have the button.

#### Scenario: MTR-048.a Put away without opening it
- **GIVEN** the synthetic world
- **WHEN** a user opens Mail, picks `For reading` and presses `Put it away` on the card of `Weekly letter, group 5`
- **THEN** that mail SHALL leave the list without having been opened, with a stamped line and Undo, the other mail SHALL still be listed, and pressing Undo SHALL list the mail under `For reading` again

### Requirement: MTR-049 A wrong part costs only itself
A wrong part of a `mail.extract_actions` answer, such as an event without an end or done words that are too long, SHALL be left out on its own; the todos and events around it SHALL still be requested. The answer SHALL have room for 2048 output tokens, and the model SHALL be asked to always list the events, none included.

#### Scenario: MTR-049.a An event without an end, and done words that are too long
- **GIVEN** a fake model that extracts a todo with done words of more than 40 characters, and an event on `2027-03-08` at `10:00` whose end, last day or todo is `null`
- **WHEN** `mail-sweep` runs
- **THEN** the todo SHALL exist with its steps and without done words, and the event SHALL be on `2027-03-08` at `10:00`

#### Scenario: MTR-049.b Room for the answer
- **WHEN** `mail-sweep` asks `mail.extract_actions` about a mail with thinking off
- **THEN** the request SHALL allow 2048 output tokens, and its output schema SHALL require `events`

### Requirement: MTR-050 A reminder of an appointment
`mail.extract_actions` SHALL be asked to list an appointment also when the mail only reminds of it, and, at `Only clear requests`, to make a todo of a reminder that asks the reader to bring, fill in or prepare something. A todo that prepares for an event the calendar already holds with a todo, from an earlier mail or paper, SHALL NOT be made again; the reminder is linked to that event (EVT-015).

#### Scenario: MTR-050.a The eval set covers reminders
- **WHEN** a developer runs the harness for `mail.extract_actions`
- **THEN** its eval set SHALL hold, in Dutch and in English, a synthetic reminder with something to bring that needs both a todo and an event

#### Scenario: MTR-050.b A reminder asks for nothing twice
- **GIVEN** the mail `Booked`, which gave the event `Appointment at Example Physio` and its todo `Bring the intake form`
- **WHEN** the reminder of it, for which a fake model extracts the same event and a todo that prepares for it, is swept
- **THEN** there SHALL be one event, following up both mails, and one todo

### Requirement: MTR-051 An action mail that got no todo
An `action` mail that never got a todo SHALL be mail for reading (MTR-021): in `for_reading` until a user puts it away, and never put away unseen.

#### Scenario: MTR-051.a For reading, then put away
- **GIVEN** a mail triaged `action` for which a fake model extracts no todos
- **WHEN** the Mail API opens it, a user puts it away, and it is opened again
- **THEN** it SHALL first be in `for_reading`, and then in `put_away`

### Requirement: MTR-052 A todo made from a mail brings its events
When a user presses `Make a todo from this` (MTR-033) on a mail without an event, the events of the answer SHALL be requested too (MTR-031). Undo SHALL remove them with the todo.

#### Scenario: MTR-052.a With its event, and undone
- **GIVEN** the `action` mail `Reminder: your appointment on Monday 8 March` without a todo or an event, and a fake model that now extracts the todo `Bring the intake form` and an event on `2027-03-08` at `10:00`
- **WHEN** a user presses `Make a todo from this`, and then Undo
- **THEN** the todo and the event, linked to each other, SHALL first follow up the mail, and then neither SHALL

### Requirement: MTR-053 A mail that could not be read for todos
When `mail.extract_actions` gives no usable answer (LLM-015), it SHALL be asked once more in the same run. When that answer is not usable either, the mail SHALL keep that it could not be read. Where `Make a todo from this` is offered, the opened mail SHALL say why it has no todo: it asks nothing, it seems to need the user but no todo was found, what it asks could not be read, or todos from mail are off in its area.

#### Scenario: MTR-053.a Asked again
- **GIVEN** an `action` mail and a fake model whose first answer about its todos is not usable and whose second names a todo and an event
- **WHEN** `mail-sweep` runs
- **THEN** the todo and the event SHALL exist

#### Scenario: MTR-053.b Not read, and it says so
- **GIVEN** an `action` mail and a fake model whose first two answers about its todos are not usable
- **WHEN** `mail-sweep` runs twice, and the Mail API opens the mail
- **THEN** the model SHALL have been asked twice in all, and the mail SHALL be in `for_reading`, say that what it asks could not be read, and offer `Make a todo from this`

#### Scenario: MTR-053.c Why an action mail has no todo
- **GIVEN** an `action` mail for which a fake model extracts no todos, and one in an area with `Todos from mail` at `Never`
- **WHEN** the Mail API opens them
- **THEN** the first SHALL say that it seems to need the user but no todo was found, and the second that todos from mail are off

### Requirement: MTR-054 When, where and what to copy
`mail.extract_actions` SHALL be asked, for each todo, for a why line that says when and where to do it, and for up to 5 values to copy, each with a label. A value SHALL be kept only when the mail holds it, white space aside; any other SHALL be left out on its own.

#### Scenario: MTR-054.a Both are asked for
- **WHEN** the instructions and the output schema of `mail.extract_actions` are read
- **THEN** both SHALL name the why line and the values to copy, and neither SHALL be required

#### Scenario: MTR-054.b On the opened card
- **GIVEN** the mail `Your bill for November` with the text `Pay € 86,40 before Friday. Reference 2026-11-0412.`, and a fake model that extracts a todo with the why line `Due Friday. Pay it from your bank app.` and the values `Amount` `€ 86,40` and `Reference` `2026-11-0412`
- **WHEN** `mail-sweep` runs and a user opens the todo's card
- **THEN** the card SHALL show that why line and both values

#### Scenario: MTR-054.c A value the mail does not hold
- **GIVEN** the same mail, and a fake model that also gives the value `Reference` `2026-99-0000`, which the mail does not hold
- **WHEN** `mail-sweep` runs
- **THEN** the todo SHALL keep the other values, and SHALL NOT keep `2026-99-0000`

### Requirement: MTR-055 The time zone a mail names
`mail.extract_actions` SHALL be able to return for each event (MTR-031) the time zone its times are in, when the mail names one or, for a flight or train, that of the place of departure. The event SHALL be at that moment, on the clock of the instance's time zone (EVT-010). When the clock time differs, the event's note SHALL start with the time as the mail wrote it. A time zone that does not exist SHALL be left out. The same holds for events from papers (ARC-031).

#### Scenario: MTR-055.a Another time zone than the instance's
- **GIVEN** the instance's time zone `Europe/London` and a fake model that extracts the event `Garden plan` on `2027-01-04` from `17:15` to `17:45` in `Europe/Amsterdam`
- **WHEN** `mail-sweep` runs
- **THEN** the event SHALL start at `2027-01-04T16:15+00:00`, end at `2027-01-04T16:45+00:00`, and have the note `17:15 Amsterdam`

#### Scenario: MTR-055.b No such time zone
- **GIVEN** the instance's time zone `Europe/Amsterdam` and the same event in the time zone `Mars/Base`
- **WHEN** `mail-sweep` runs
- **THEN** the event SHALL start at `2027-01-04T17:15+01:00` and have no note

### Requirement: MTR-059 The calendar file of a mail
For a mail triaged anything but `noise`, `mail-sweep` SHALL read the calendar files (iCalendar) it carries, attached or in its body, on the instance, and SHALL request each event in them (at most 20) following up the mail, whether or not a model answers about its todos. The event's note SHALL name the organiser, and its link SHALL be the online meeting's. When the mail could not be sorted, the event SHALL be a Maybe (EVT-004). An answer to an invitation and an unreadable file SHALL add nothing.

#### Scenario: MTR-059.a Without the model
- **GIVEN** an `action` mail with a calendar file, and a fake model whose answers about its todos and events are not usable
- **WHEN** `mail-sweep` runs
- **THEN** the file's event SHALL be `planned`, and follow up the mail

#### Scenario: MTR-059.b Noise, and a mail that could not be sorted
- **GIVEN** a mail with a calendar file triaged `noise`, and one triaged with a confidence below the threshold
- **WHEN** `mail-sweep` runs
- **THEN** the first SHALL give no event, and the second a `proposed` one

#### Scenario: MTR-059.c An answer to an invitation
- **GIVEN** a mail whose calendar file is a `REPLY`, and one whose calendar file is damaged
- **WHEN** `mail-sweep` runs
- **THEN** there SHALL be no event, and the sweep SHALL succeed

#### Scenario: MTR-059.d All day, over several days
- **GIVEN** a calendar file with an all-day event whose start is `2027-02-01` and whose end, not included, is `2027-02-04`
- **WHEN** `mail-sweep` runs
- **THEN** the event SHALL be all day from `2027-02-01` to `2027-02-03`

### Requirement: MTR-060 A repeating appointment in a calendar file
An event that repeats SHALL be requested once, on its first date on or after the date of the mail, and its note SHALL say that it repeats.

#### Scenario: MTR-060.a The next date
- **GIVEN** a mail of `2027-01-12` with a calendar file holding `Choir` every week from `2027-01-04` at `20:00`, without `2027-01-18`
- **WHEN** `mail-sweep` runs
- **THEN** there SHALL be one event, on `2027-01-25` at `20:00`, whose note says that it repeats every week

#### Scenario: MTR-060.b One date moved
- **GIVEN** that event, and a later mail whose calendar file moves only the date `2027-01-25` to `2027-01-26` at `19:00`
- **WHEN** the later mail is swept
- **THEN** there SHALL be one event, on `2027-01-26` at `19:00`

### Requirement: MTR-061 What the model adds to a calendar file
For a mail with a calendar file, an event of `mail.extract_actions` that shares its day or title with one of the file SHALL NOT be requested. Its note, values to copy, link, place and todo SHALL complete the file's event, and SHALL NOT replace its title or times.

#### Scenario: MTR-061.a The file's times win
- **GIVEN** the instance's time zone `Europe/London`, and a mail with a calendar file holding `Garden plan` on `2027-01-04` from `17:15` to `17:45` in `Europe/Amsterdam` by the organiser `Anna Example`, for which a fake model extracts `Garden plan` on `2027-01-04` at `17:15` with the value `Booking reference` `K7QX2M` and a todo that goes with it
- **WHEN** `mail-sweep` runs
- **THEN** there SHALL be one event, from `2027-01-04T16:15+00:00` to `2027-01-04T16:45+00:00`, that names `Anna Example`, carries that value and links to the todo

#### Scenario: MTR-061.b Another event in the words
- **GIVEN** a mail with a calendar file holding `Flight to Lisbon` on `2027-02-01`, for which a fake model also extracts `Dinner at Casa Example` on `2027-02-03`
- **WHEN** `mail-sweep` runs
- **THEN** both events SHALL exist

### Requirement: MTR-062 Something to do only in case
At `Only clear requests`, `mail.extract_actions` SHALL be asked to make no todo of what the reader only has to do in case something happens, such as cancelling an appointment when they can't come. The events of the mail SHALL be listed all the same.

#### Scenario: MTR-062.a The eval set covers it
- **WHEN** a developer runs the harness for `mail.extract_actions`
- **THEN** its eval set SHALL hold, in Dutch and in English, a synthetic reminder that asks to cancel when the reader can't come, which needs an event and no todo

### Requirement: MTR-063 The mailbox follows what is put away
When tidying is on (CON-012), putting away a mail that is in `INBOX` (MTR-023) SHALL mark it read and move it to the completed folder, applied at once as the user's own actions (AUT-004), whatever the scope's autonomy. Undoing SHALL undo those actions too. With tidying off, nothing SHALL change in the mailbox.

#### Scenario: MTR-063.a Tidying is off
- **GIVEN** an `fyi` mail in `INBOX` of a connection with tidying off
- **WHEN** `alex` puts it away
- **THEN** it SHALL be in `put_away`, and the server SHALL have received no writing command

### Requirement: MTR-064 Putting away when the mailbox can't follow
Putting a mail away (MTR-023) SHALL never fail because of its mailbox. When the server can't be reached, the mailbox actions SHALL be applied on the next `mail-sweep` that reaches it, unless the mail was taken back before; the same SHALL hold for taking one back. A mail that is no longer in `INBOX` SHALL be put away without a mailbox action.

#### Scenario: MTR-064.a The server can't be reached
- **GIVEN** two `fyi` mails in `INBOX`, tidying on, and a mail server that is down
- **WHEN** `alex` puts both away, takes the second back, and `mail-sweep` runs once the server is up again
- **THEN** both SHALL have been in `put_away` at once, and after the run the first SHALL be read in the completed folder and the second SHALL be in `INBOX`

#### Scenario: MTR-064.c Taken back while the server can't be reached
- **GIVEN** an `fyi` mail that `alex` put away, read in the completed folder, and a mail server that is down
- **WHEN** `alex` takes it back, and `mail-sweep` runs once the server is up again
- **THEN** it SHALL have been in `for_reading` at once, and after the run be unread in `INBOX`

#### Scenario: MTR-064.b Already moved out of the inbox
- **GIVEN** an `fyi` mail that is in the completed folder and not in `INBOX`, and another that a user moved out of `INBOX` in another mail app after the last sweep
- **WHEN** `alex` puts both away
- **THEN** both SHALL be in `put_away`, neither SHALL have a failed action, and the server SHALL have received no `STORE` or `MOVE`

### Requirement: MTR-065 Mail that left the inbox by hand is put away
When a `mail-sweep` finds that a categorised or waiting mail it knew in `INBOX` is no longer there, the mail SHALL count as put away (MTR-023), with tidying on or off, and its history SHALL say why. No writing command SHALL be sent, and its pending mailbox proposals SHALL be `dismissed`. An open todo SHALL stay open and keep its mail in `needs_you`. In a run that finds `INBOX` renumbered (MIN-004), no mail SHALL be put away for this reason.

#### Scenario: MTR-065.a Archived and deleted in another mail app
- **GIVEN** three `fyi` mails in `INBOX`, tidying on, and every mailbox tool at `suggest`
- **WHEN** a user archives the first and deletes the second in another mail app, and `mail-sweep` runs
- **THEN** the first two SHALL be in `put_away` with no pending proposal, the third SHALL be in `for_reading`, and the server SHALL have received no writing command

#### Scenario: MTR-065.b Its todo stays
- **GIVEN** an `action` mail in `INBOX` with an open todo
- **WHEN** a user archives it in another mail app, `mail-sweep` runs, and `alex` then turns the todo down
- **THEN** the todo SHALL have stayed open and the mail in `needs_you` until then, and the mail SHALL be in `put_away` after it

#### Scenario: MTR-065.c Tidying is off
- **GIVEN** an `fyi` mail in `INBOX` of a connection with tidying off
- **WHEN** a user archives it in another mail app, and `mail-sweep` runs
- **THEN** it SHALL be in `put_away`

#### Scenario: MTR-065.d A renumbered inbox that is still filling
- **GIVEN** two `fyi` mails in `INBOX`, which the server renumbers with a new UIDVALIDITY while it holds only the first
- **WHEN** `mail-sweep` runs, the second mail appears in `INBOX`, and `mail-sweep` runs again
- **THEN** both mails SHALL be in `for_reading` after each run

#### Scenario: MTR-065.e Archived before it was sorted
- **GIVEN** a mail in `INBOX` waiting for a model, tidying on, and every mailbox tool at `act_with_undo`
- **WHEN** a user archives it in another mail app, a model becomes reachable that triages it `fyi`, and `mail-sweep` runs
- **THEN** it SHALL be in `put_away`, no mailbox action SHALL be requested for it, and the run SHALL succeed

### Requirement: MTR-066 Mail back in the inbox is for reading again
When a `mail-sweep` finds in `INBOX` a mail that had left it and was put away (MTR-023, MTR-065), the mail SHALL no longer count as put away, and its history SHALL say why. Putting it away again SHALL move it again (MTR-063). A move of the assistant that is moved back SHALL stay a correction (MTR-013).

#### Scenario: MTR-066.a Put away in autodo, moved back by hand
- **GIVEN** an `fyi` mail that `alex` put away, which moved it to the completed folder
- **WHEN** a user moves it back to `INBOX` in another mail app, `mail-sweep` runs, and `alex` puts it away again
- **THEN** it SHALL be in `for_reading` and stay in `INBOX` after the run, and be in `put_away` and the completed folder after that

#### Scenario: MTR-066.b Archived by hand, moved back by hand
- **GIVEN** an `fyi` mail that was put away because a user archived it in another mail app
- **WHEN** a user moves it back to `INBOX`, and `mail-sweep` runs
- **THEN** it SHALL be in `for_reading`, and its history SHALL list that it left the inbox and that it came back

### Requirement: MTR-067 One todo for one purpose
`mail.extract_actions` SHALL be asked for one todo for everything a mail asks for one purpose, such as a list of checks for one account, with what is asked as its steps. It SHALL be asked for another todo only for something with its own due date or that has nothing to do with the first.

#### Scenario: MTR-067.a It is asked for
- **WHEN** the instructions of `mail.extract_actions` are read
- **THEN** they SHALL ask for one todo for one purpose, and for another only for something with its own due date or that is unrelated

#### Scenario: MTR-067.b The eval set covers it
- **WHEN** a developer runs the harness for `mail.extract_actions`
- **THEN** its eval set SHALL hold, in Dutch and in English, a synthetic mail with a list of security checks that needs one todo, and a mail that asks two things by different dates, which needs two

### Requirement: MTR-068 Titles without the due date
`mail.extract_actions` SHALL be asked to leave a todo's due date out of its title, since the due date is shown beside it.

#### Scenario: MTR-068.a It is asked for
- **WHEN** the instructions of `mail.extract_actions` are read
- **THEN** they SHALL say that a title never holds the todo's due date
