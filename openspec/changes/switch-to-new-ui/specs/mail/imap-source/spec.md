## RENAMED Requirements
- FROM: `### Requirement: MIN-008 A mail's page`
- TO: `### Requirement: MIN-008 A mail's text`

## MODIFIED Requirements

### Requirement: MIN-009 Failures and recovery
A sweep that cannot reach a connection, cannot log in, or meets a certificate that is not trusted SHALL fail for that connection with the reason `not reachable`, `login failed` or `certificate changed`, SHALL go on with the other connections, and SHALL import nothing partial: a message is either fully imported or not at all. The next run SHALL retry from the last imported UID. The connection SHALL say `Needs you` in Connections (CON-001) until a sweep succeeds.

#### Scenario: MIN-009.a Bridge is not running
- **GIVEN** two mail connections, one of which points at a port where nothing listens
- **WHEN** `mail-sweep` runs
- **THEN** the run SHALL be recorded as `failed` with a message naming that connection and `not reachable`, the other connection's new mail SHALL be imported, and Connections SHALL show the first connection as `Needs you`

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
- **THEN** the run SHALL succeed and Connections SHALL show the connection as `Fine`

### Requirement: MIN-002 The mail sweep
The `mail-sweep` job SHALL, for each mail connection tied to this instance, import every message in its swept mailboxes whose UID is above the last one imported. A run SHALL record per connection how many messages it imported, and SHALL be one import batch per connection. The interval SHALL be a setting, 15 minutes by default, between 5 and 1440 minutes.

#### Scenario: MIN-002.a New mail is imported
- **GIVEN** a mail connection whose last sweep imported up to UID `12` of `INBOX`, and the server now holds UIDs `13` and `14`
- **WHEN** `mail-sweep` runs
- **THEN** both messages SHALL be imported in one batch, and the run SHALL be recorded as `succeeded` with a message that starts with `imap-test: 2 new`

#### Scenario: MIN-002.b The interval is a setting
- **WHEN** a user sets `mail.check_minutes` to `60`
- **THEN** the scheduler SHALL start `mail-sweep` 60 minutes after its latest run started, and the audit log SHALL record the change; the values `0` and `2000` SHALL be refused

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
- **THEN** its mail record SHALL hold the connection, `INBOX`, the UIDVALIDITY, UID `7`, the import batch and the adapter version

#### Scenario: MIN-003.c Mail lands in the default scope
- **GIVEN** a mail connection with default scope `Household`, and no reachable model
- **WHEN** a message is imported
- **THEN** its mail SHALL belong to `Household`

### Requirement: MIN-006 Backfill on request
A backfill of the last N days (1 to 365) SHALL be possible for each swept mailbox. Before anything is imported it SHALL count the number of messages and their total size on the server, and wait for confirmation. A confirmed backfill SHALL be imported by the next sweep runs, and its mails SHALL be marked `backfill`. Backfill SHALL be audited.

#### Scenario: MIN-006.a The estimate
- **GIVEN** an `INBOX` holding 12 messages from the last 30 days, of 4 MB in total, and 8 older ones
- **WHEN** a user asks for a backfill of 30 days
- **THEN** the estimate SHALL be `12 messages, 4 MB`, and nothing SHALL be imported yet

#### Scenario: MIN-006.b Confirming imports them
- **WHEN** the user confirms the backfill of MIN-006.a and `mail-sweep` runs
- **THEN** the 12 messages SHALL be imported and marked `backfill`, the 8 older ones SHALL NOT, and the audit log SHALL record the backfill with its window and the user

#### Scenario: MIN-006.c Cancelling imports nothing
- **WHEN** the estimate of MIN-006.a is not confirmed
- **THEN** no message older than the connection SHALL be imported

### Requirement: MIN-008 A mail's text
A mail's text SHALL be its text part when there is one; otherwise its HTML part converted to plain text. No part
of a mail SHALL be rendered as HTML, and no remote resource SHALL be loaded. Each attachment SHALL be kept with
its name, type and size.

#### Scenario: MIN-008.a Text and attachments
- **GIVEN** a mail with a text part and the attachment `invoice-2027-001.pdf`, filed as a paper
- **WHEN** a user opens it in Mail
- **THEN** the answer SHALL hold the text and list `invoice-2027-001.pdf` with the paper it became

#### Scenario: MIN-008.b HTML is shown as text
- **GIVEN** a mail with only an HTML part that contains a script, an image from `https://tracker.example.com/p.gif`
  and a link
- **WHEN** a user opens it in Mail
- **THEN** the mail SHALL be given as its readable text, with the link's address after its text, and with no
  script, image, style or address of `tracker.example.com`

#### Scenario: MIN-008.c Header text is escaped
- **GIVEN** a mail whose subject is `<b>Hello</b>`
- **WHEN** a user opens the mail in Mail
- **THEN** its subject SHALL be given as the literal text `<b>Hello</b>`, which the app shows as text

### Requirement: MIN-010 The mail module
Mail SHALL declare itself as the module `mail` with a description (SCP-014), so a scope can enable it. The module SHALL declare the mailbox tools (MBX-002) and the workloads `mail.triage` (MTR-003) and `mail.extract_actions` (MTR-010).

#### Scenario: MIN-010.a The module is listed
- **WHEN** the modules are listed
- **THEN** the module `mail` SHALL be there with its description

#### Scenario: MIN-010.b The module's tools
- **WHEN** the tools are listed
- **THEN** `mail.mark_read`, `mail.label`, `mail.move` and `mail.create_mailbox` SHALL be there under the module `mail` with their effect classes

#### Scenario: MIN-010.c The module's workloads
- **WHEN** the workloads are listed
- **THEN** `mail.triage` and `mail.extract_actions` SHALL be there, and `document.extract_fields` for the module `archive`

## REMOVED Requirements

### Requirement: MIN-007 The Mail page
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: The Mail screen (MTR-019 to MTR-024).

