# mail/imap-source Specification

## Purpose

Reading mail from any IMAP server (reading never changes the mailbox; changes are in `mail/mailbox-actions`): which mailboxes are swept, how each message is imported once
with its raw bytes and source, backfill, failures, and the Mail pages. Presets such as Proton Bridge and Gmail only
fill in a generic connection (constitution P1, P3, P4).

## Requirements

### Requirement: MIN-001 The IMAP client is read-only
The IMAP client SHALL read with only `CAPABILITY`, `STARTTLS`, `LOGIN`, `LIST`, `STATUS`, `EXAMINE`, `UID SEARCH`, `UID FETCH` (of `BODY.PEEK` sections, `FLAGS`, `INTERNALDATE`, `RFC822.SIZE`, `UID`, and `EMAILID` with `OBJECTID`), `NOOP` and `LOGOUT`, open mailboxes for reading with `EXAMINE` only, and connect only to the connection's host and port. Writes are only as MBX-001 allows; anything else SHALL be refused before it is sent.

#### Scenario: MIN-001.a A sweep sends only the allowed commands
- **GIVEN** a recording test IMAP server holding 3 unread messages in `INBOX`, and a mail connection to it
- **WHEN** a sweep runs
- **THEN** every command the server received SHALL be in the allowed set, `INBOX` SHALL have been opened with `EXAMINE`, and all 3 messages SHALL still be unread with their flags unchanged

#### Scenario: MIN-001.b Other commands are refused
- **WHEN** the reading client is asked to send `SELECT`, `STORE`, `COPY`, `MOVE`, `CREATE`, `DELETE`, `RENAME`, `APPEND`, `EXPUNGE`, or a `UID FETCH` of `BODY[]`
- **THEN** it SHALL refuse with an error naming the command, and the server SHALL receive nothing for it

#### Scenario: MIN-001.c Only the declared host
- **GIVEN** a mail connection declaring `127.0.0.1` port `1143`
- **WHEN** its client is asked to connect to another host or port
- **THEN** the connection SHALL be refused before any byte is sent, and a server listening there SHALL receive nothing

### Requirement: MIN-002 The mail sweep
The `mail-sweep` job SHALL, for each mail connection tied to this instance, import every message in its swept mailboxes whose UID is above the last one imported. A run SHALL record per connection how many messages it imported, and SHALL be one import batch per connection. The interval SHALL be a setting, 15 minutes by default, between 5 and 1440 minutes.

#### Scenario: MIN-002.a New mail is imported
- **GIVEN** a mail connection whose last sweep imported up to UID `12` of `INBOX`, and the server now holds UIDs `13` and `14`
- **WHEN** `mail-sweep` runs
- **THEN** both messages SHALL be imported in one batch, and the run SHALL be recorded as `succeeded` with a message that starts with `imap-test: 2 new`

#### Scenario: MIN-002.b The interval is a setting
- **WHEN** a user sets the sweep interval to `60` minutes on the mail settings page
- **THEN** the scheduler SHALL start `mail-sweep` 60 minutes after its latest run started, and the audit log SHALL record the change; the values `0` and `2000` SHALL be refused with a message

#### Scenario: MIN-002.c Catching up after a stop
- **GIVEN** the instance was stopped for 3 days while 40 messages arrived in `INBOX`
- **WHEN** the instance starts and a user logs in
- **THEN** one `mail-sweep` run SHALL start within 2 minutes of the login and import all 40 messages

### Requirement: MIN-003 Raw message and source record
Each imported message SHALL be stored as raw bytes in the encrypted object store (ING-009), never in plain text outside it. Its mail record SHALL hold the connection, mailbox, UIDVALIDITY, UID, Message-ID, sha256 of the raw message, adapter version, import batch, internal date, and parsed sender, recipients, subject and date. Each mail SHALL be an item that starts in the connection's default scope (SCP-006); `scope.assign` MAY move it (MTR-001).

#### Scenario: MIN-003.a The raw message is kept exactly
- **WHEN** a message is imported and its raw message is read back from the object store
- **THEN** the bytes SHALL equal the bytes the server returned for `BODY.PEEK[]`

#### Scenario: MIN-003.b The source is recorded
- **WHEN** a message with Message-ID `<a1@example.com>` is imported from `INBOX` UID `7`
- **THEN** its mail page SHALL show the connection, `INBOX`, the UIDVALIDITY, UID `7`, the import batch and the adapter version

#### Scenario: MIN-003.c Mail lands in the default scope
- **GIVEN** a mail connection with default scope `Household`, and no reachable model
- **WHEN** a message is imported
- **THEN** its mail SHALL belong to `Household`

### Requirement: MIN-004 Each mail is imported once
Within one connection, a message SHALL be the same mail as an imported one when it has the same stable id (MIN-012). The same mail found again SHALL add its location (mailbox and UID) to the existing mail and SHALL create no new mail, item or object. When a mailbox's UIDVALIDITY changes, the sweep SHALL scan that mailbox again from the start and SHALL apply the same rule.

#### Scenario: MIN-004.a A second sweep imports nothing new
- **GIVEN** a sweep has imported 3 messages
- **WHEN** the same mailbox is swept again from UID `0`
- **THEN** there SHALL still be 3 mails, 3 items and 3 raw objects

#### Scenario: MIN-004.b The same mail in INBOX and Sent
- **GIVEN** a connection that sweeps `INBOX` and `Sent`, and a message with Message-ID `<self@example.com>` in both
- **WHEN** a sweep runs
- **THEN** there SHALL be one mail with two locations, `INBOX` and `Sent`

#### Scenario: MIN-004.c A UIDVALIDITY reset
- **GIVEN** 3 imported mails from `INBOX`, after which the server renumbers `INBOX` with a new UIDVALIDITY and new UIDs
- **WHEN** a sweep runs
- **THEN** there SHALL still be 3 mails, each location SHALL carry the new UIDVALIDITY and UID, and the run message SHALL say that `INBOX` was renumbered

### Requirement: MIN-005 A new connection starts at new mail
The first sweep of a new connection SHALL record each swept mailbox's next UID and SHALL import nothing older, unless a backfill was confirmed (MIN-006). Enabling `Sent` on an existing connection SHALL likewise start `Sent` at its next UID.

#### Scenario: MIN-005.a Existing mail is not imported
- **GIVEN** a server whose `INBOX` holds 50 messages
- **WHEN** a user adds a connection to it without a backfill and `mail-sweep` runs
- **THEN** no mail SHALL be imported, and a message that arrives afterwards SHALL be imported by the next sweep

#### Scenario: MIN-005.b Enabling Sent later
- **GIVEN** a connection sweeping `INBOX`, and a `Sent` mailbox holding 20 messages
- **WHEN** a user enables `Sent` and `mail-sweep` runs
- **THEN** none of the 20 messages SHALL be imported

### Requirement: MIN-006 Backfill on request
The connection page SHALL offer a backfill of the last N days (1 to 365) for each swept mailbox. Before anything is imported it SHALL show the number of messages and their total size, counted on the server, and ask for confirmation. A confirmed backfill SHALL be imported by the next sweep runs, and its mails SHALL be marked `backfill`. Backfill SHALL be audited.

#### Scenario: MIN-006.a The estimate
- **GIVEN** an `INBOX` holding 12 messages from the last 30 days, of 4 MB in total, and 8 older ones
- **WHEN** a user asks for a backfill of 30 days
- **THEN** the page SHALL show `12 messages, 4 MB` with a confirm button, and nothing SHALL be imported yet

#### Scenario: MIN-006.b Confirming imports them
- **WHEN** the user confirms the backfill of MIN-006.a and `mail-sweep` runs
- **THEN** the 12 messages SHALL be imported and marked `backfill`, the 8 older ones SHALL NOT, and the audit log SHALL record the backfill with its window and the user

#### Scenario: MIN-006.c Cancelling imports nothing
- **WHEN** the user leaves the estimate of MIN-006.a without confirming
- **THEN** no message older than the connection SHALL be imported

### Requirement: MIN-007 The Mail page
A Mail page SHALL list imported mails, newest first, with sender, subject, date, scope and mailbox, filterable by scope and connection, with paging. A mail SHALL be shown only through autodo's own pages. When there is no mail connection, the page SHALL say how to add one.

#### Scenario: MIN-007.a Listing and filtering
- **GIVEN** mails in `Household` and `Example BV`
- **WHEN** a user opens the Mail page and filters on `Example BV`
- **THEN** only the mails of `Example BV` SHALL be listed, newest first

#### Scenario: MIN-007.b No connection yet
- **WHEN** a user opens the Mail page and no mail connection exists
- **THEN** the page SHALL say that no mailbox is connected and link to adding one

### Requirement: MIN-008 A mail's page
A mail's page SHALL show its sender, recipients, date, subject and scope, its text, its attachments with name, type and size, and its source (MIN-003.b). A text part SHALL be shown when there is one; otherwise an HTML part SHALL be shown converted to plain text. No part of a mail SHALL be rendered as HTML, and no remote resource SHALL be loaded. Each attachment SHALL be downloadable as a file.

#### Scenario: MIN-008.a Text and attachments
- **GIVEN** a mail with a text part and the attachment `invoice-2027-001.pdf`
- **WHEN** a user opens its page
- **THEN** the page SHALL show the text and list `invoice-2027-001.pdf` with its type and size, and downloading it SHALL return the attachment's bytes as a file

#### Scenario: MIN-008.b HTML is shown as text
- **GIVEN** a mail with only an HTML part that contains a script, an image from `https://tracker.example.com/p.gif` and a link
- **WHEN** a user opens its page
- **THEN** the page SHALL show the readable text, SHALL contain no `script` or `img` element from the mail, and the browser SHALL request nothing from `tracker.example.com`

#### Scenario: MIN-008.c Header text is escaped
- **GIVEN** a mail whose subject is `<b>Hello</b>`
- **WHEN** a user opens the Mail page and the mail's page
- **THEN** both SHALL show the literal text `<b>Hello</b>`

### Requirement: MIN-009 Failures and recovery
A sweep that cannot reach a connection, cannot log in, or meets a certificate that is not trusted SHALL fail for that connection with the reason `not reachable`, `login failed` or `certificate changed`, SHALL go on with the other connections, and SHALL import nothing partial: a message is either fully imported or not at all. The next run SHALL retry from the last imported UID. The connection SHALL be listed as unreachable on the briefing (BRF-003) until a sweep succeeds.

#### Scenario: MIN-009.a Bridge is not running
- **GIVEN** two mail connections, one of which points at a port where nothing listens
- **WHEN** `mail-sweep` runs
- **THEN** the run SHALL be recorded as `failed` with a message naming that connection and `not reachable`, the other connection's new mail SHALL be imported, and the briefing SHALL list the first connection as unreachable

#### Scenario: MIN-009.b A wrong password
- **GIVEN** a connection whose server refuses its login
- **WHEN** `mail-sweep` runs
- **THEN** the run SHALL fail with `login failed` for that connection, and the message SHALL NOT contain the password

#### Scenario: MIN-009.c Interrupted mid-sweep
- **GIVEN** a server that drops the connection after sending 2 of 5 new messages
- **WHEN** `mail-sweep` runs and then runs again with the server working
- **THEN** after the second run there SHALL be exactly 5 mails, each with its raw object

#### Scenario: MIN-009.d Back again
- **GIVEN** the connection of MIN-009.a listed as unreachable
- **WHEN** its server is started and `mail-sweep` runs
- **THEN** the run SHALL succeed and the briefing SHALL no longer list the connection

### Requirement: MIN-010 The mail module
Mail SHALL declare itself as the module `mail` with a description (SCP-014), so a scope can enable it. The module SHALL declare the mailbox tools (MBX-002) and the workloads `mail.triage` (MTR-003) and `mail.extract_actions` (MTR-010).

#### Scenario: MIN-010.a The module is listed
- **WHEN** a user opens a scope's page
- **THEN** the module `mail` SHALL be offered with its description

#### Scenario: MIN-010.b The module's tools
- **WHEN** a user opens the tools page
- **THEN** `mail.mark_read`, `mail.label`, `mail.move` and `mail.create_mailbox` SHALL be listed under the module `mail` with their effect classes

#### Scenario: MIN-010.c The module's workloads
- **WHEN** a user opens the AI tasks page
- **THEN** `mail.triage` and `mail.extract_actions` SHALL be listed, and `document.extract_fields` SHALL be listed for the module `archive`

### Requirement: MIN-011 Swept mailboxes
A connection SHALL sweep `INBOX` and, when enabled, its sent mailbox: the one whose `LIST` attributes include `\Sent`, else the one named `Sent`. No other mailbox SHALL be swept.

#### Scenario: MIN-011.a The sent mailbox is found by its attribute
- **GIVEN** a server listing `INBOX`, `Sent Items` with the attribute `\Sent`, `All Mail` with `\All` and `Labels/Example`
- **WHEN** a connection with Sent enabled is swept
- **THEN** only `INBOX` and `Sent Items` SHALL be examined

### Requirement: MIN-012 The stable id
A message's stable id SHALL be its `EMAILID` when the server offers `OBJECTID` (RFC 8474), else its Message-ID, else the sha256 of the raw message. No server-specific header SHALL be used.

#### Scenario: MIN-012.a A message without a Message-ID
- **GIVEN** a message without a Message-ID header
- **WHEN** it is swept twice, and an otherwise identical message with one changed byte is swept once
- **THEN** there SHALL be two mails

#### Scenario: MIN-012.b The server's own id wins
- **GIVEN** a server offering `OBJECTID`, and two messages with the same Message-ID `<dup@example.com>` but the `EMAILID`s `M1` and `M2`
- **WHEN** a sweep runs
- **THEN** there SHALL be two mails

### Requirement: MIN-013 Local mail bridges work as plain IMAP
The source SHALL work, with no server-specific settings or code, against a server that behaves like a local mail bridge as described in `docs/integrations.md` (Proton Bridge).

#### Scenario: MIN-013.a A bridge-like server from start to resync
- **GIVEN** a test IMAP server that listens on loopback only, offers `STARTTLS` with a self-signed certificate for `127.0.0.1`, offers `MOVE` but neither `SPECIAL-USE` nor `OBJECTID`, marks mailboxes with `\Sent`, `\Archive` and `\All`, lists `\Noselect` parents `Labels` and `Folders`, and holds 2 messages in `INBOX`, 1 in `Sent` and all 3 again in `All Mail`
- **WHEN** a user adds a connection to `127.0.0.1` with `starttls` and Sent enabled, trusts the certificate, confirms a backfill of 30 days, `mail-sweep` runs, the server renumbers every mailbox with a new UIDVALIDITY, and `mail-sweep` runs again
- **THEN** there SHALL be exactly 3 mails, `All Mail`, `Labels` and `Folders` SHALL never have been examined, every command SHALL have been in the MIN-001 set, and no message's flags SHALL have changed
