# mail/mailbox-actions Specification

## Purpose

The reversible changes the assistant may make in an IMAP mailbox (mark read, label, move) and the irreversible
one it may only propose (create a label or folder): the write contract, the tools and their inverses, finding the
right message, and failed writes. Generic IMAP; presets only fill in settings.

## Requirements

### Requirement: MBX-001 The write contract
To change a mailbox the IMAP client SHALL add to the reading commands (MIN-001) only `SELECT` of a swept mailbox or a declared target, `UID STORE` of `+FLAGS.SILENT` or `-FLAGS.SILENT` with `\Seen` or a declared keyword, `UID COPY` and `UID MOVE` to a declared target, and `CREATE` under a declared prefix. It SHALL never send `EXPUNGE`, `CLOSE`, `DELETE`, `RENAME`, `APPEND` or SMTP; anything else SHALL be refused before it is sent.

#### Scenario: MBX-001.a Mailbox actions send only the allowed commands
- **GIVEN** a recording test IMAP server and a connection with mailbox actions on
- **WHEN** every mailbox tool is applied once and then undone
- **THEN** every command the server received SHALL be in the reading or writing set, and no message SHALL have been deleted from any mailbox

#### Scenario: MBX-001.b Other writes are refused
- **WHEN** the client is asked to send `EXPUNGE`, `CLOSE`, `DELETE`, `RENAME`, `APPEND`, a `STORE` of `\Deleted` or `\Flagged`, a `COPY` or `MOVE` to a mailbox that is not a declared target, or a `CREATE` outside the declared prefixes
- **THEN** it SHALL refuse with an error naming the command, and the server SHALL receive nothing for it

#### Scenario: MBX-001.c Reading stays read-only
- **GIVEN** a connection with mailbox actions on and nothing to apply
- **WHEN** `mail-sweep` runs
- **THEN** the server SHALL have received no `SELECT` and no writing command

### Requirement: MBX-002 The mailbox tools
The `mail` module SHALL declare the tools `mail.mark_read`, `mail.label` and `mail.move` with the effect class `external_reversible`, and `mail.create_mailbox` with `external_irreversible` (AUT-001). All four SHALL start at `suggest` in every scope. Each acts on one mail in one connection, and each reversible tool SHALL have an inverse (ACT-005).

#### Scenario: MBX-002.a The tools and their defaults
- **WHEN** the tools are listed
- **THEN** the four tools SHALL be there with their effect classes, and each SHALL be at `suggest` in a new scope

### Requirement: MBX-003 Mark read
`mail.mark_read` SHALL set `\Seen` on the mail's message in `INBOX`; its inverse SHALL remove `\Seen`. A mail already read on the server SHALL get no `mail.mark_read` request.

#### Scenario: MBX-003.a Mark read and undo
- **GIVEN** an unread mail and `mail.mark_read` at `act_with_undo`
- **WHEN** it is triaged `noise`, and then a user undoes the mark-read action
- **THEN** the message SHALL have `\Seen` after the first step and SHALL not have it after the undo, with its other flags unchanged

#### Scenario: MBX-003.b Already read
- **GIVEN** a message that arrived with `\Seen`
- **WHEN** it is triaged `fyi`
- **THEN** no `mail.mark_read` action SHALL be recorded for it

### Requirement: MBX-004 Labels
`mail.label` SHALL add a label to a mail, as the connection's label mode says (CON-012): as an IMAP keyword, or by `UID COPY` into the label mailbox under the label prefix. Its inverse SHALL remove the keyword, or `UID MOVE` the label copy back to the mailbox the message is in now. Label mailboxes need `MOVE` and `UIDPLUS`; without what its mode needs, `mail.label` SHALL be unavailable with the reason.

#### Scenario: MBX-004.a A keyword label
- **GIVEN** a connection with label mode `keywords`, on a server that allows new keywords, and `mail.label` at `act_with_undo`
- **WHEN** a mail in `Household` is triaged `action`, and a user then undoes the label `Action`
- **THEN** the message SHALL carry keywords for `Household` and `Action`, and after the undo only the one for `Household`

#### Scenario: MBX-004.b A label mailbox
- **GIVEN** a connection with label mode `label mailboxes` and prefix `Labels/`, a server where `Labels/Household` exists, and `mail.label` at `act_with_undo`
- **WHEN** a mail in `Household` is triaged `fyi`, a user puts it away, and then undoes the label
- **THEN** `Labels/Household` SHALL have held a copy after the label step, and after the undo it SHALL hold none while the message stays in the completed folder

#### Scenario: MBX-004.c A server that can't keep keywords
- **GIVEN** a connection with label mode `keywords` on a server whose `PERMANENTFLAGS` do not allow new keywords
- **WHEN** a mail is triaged `action`
- **THEN** no label action SHALL be requested, and the connection check SHALL report that this server can't keep labels as keywords

### Requirement: MBX-005 Moves
`mail.move` SHALL `UID MOVE` a mail's message from `INBOX` to the completed folder; its inverse SHALL move it back to `INBOX` from the mailbox it went to, also when the setting names another one by then. A server without `MOVE` SHALL get no moves: `mail.move` SHALL be unavailable with the reason, and a move SHALL never be emulated with `COPY`, `\Deleted` or `EXPUNGE`.

#### Scenario: MBX-005.a Move and undo
- **GIVEN** a server whose `Archive` has the attribute `\Archive`, a connection with the completed folder `\Archive`, and `mail.move` at `act_with_undo`
- **WHEN** a mail is triaged `fyi`, and a user puts it away and then undoes the move
- **THEN** the message SHALL be in `Archive` and not in `INBOX` after the move, and back in `INBOX` after the undo, with the mail's locations updated each time

#### Scenario: MBX-005.b No MOVE, no moves
- **GIVEN** a server without the `MOVE` capability and a connection with mailbox actions on
- **WHEN** a mail is triaged `noise`
- **THEN** no move SHALL be requested, the server SHALL receive no `COPY`, `STORE` of `\Deleted` or `EXPUNGE`, and the connection test SHALL say `moves not supported`

#### Scenario: MBX-005.c Undone after the folder changed
- **GIVEN** a mail that `mail.move` moved to `Done`, the completed folder at that time
- **WHEN** the completed folder is set to `\Archive`, and a user then undoes the move
- **THEN** the message SHALL be back in `INBOX`

### Requirement: MBX-006 Creating a missing label or folder
When a label mailbox a mail needs does not exist, the assistant SHALL propose `mail.create_mailbox` for it once, under the declared prefix; it SHALL be applied only after a user approves it (AUT-005). The actions that need it SHALL wait with the reason `waiting for <mailbox>`, and SHALL be requested on the first run after it exists. A rejected creation SHALL drop the waiting actions.

#### Scenario: MBX-006.a A missing label is proposed once
- **GIVEN** a connection with label mode `label mailboxes`, prefix `Labels/`, no `Labels/Household`, and `mail.label` at `act`
- **WHEN** two mails in `Household` are triaged `fyi`, a user approves the creation, and `mail-sweep` runs again
- **THEN** one `mail.create_mailbox` proposal for `Labels/Household` SHALL have been made, both labels SHALL wait until it is approved, and after the next run both mails SHALL be labelled

#### Scenario: MBX-006.b Nothing is created outside the prefix
- **GIVEN** a connection with label mode `label mailboxes` and prefix `Labels/`
- **WHEN** a mail is triaged `noise` and there is no `Labels/Noise`
- **THEN** the proposal SHALL be to create `Labels/Noise`, and no `CREATE` of any other name SHALL be sent

### Requirement: MBX-007 The right message, or none
Before writing, the client SHALL check that the message at the mail's recorded UID in the current UIDVALIDITY still has the mail's stable id. If it doesn't, it SHALL look the message up by its stable id in that mailbox; if it is not found, the action SHALL fail with `message not found` and nothing SHALL be written.

#### Scenario: MBX-007.a A renumbered mailbox
- **GIVEN** a mail with a pending `mail.move` proposal, after which the server renumbers `INBOX`
- **WHEN** a user approves the proposal
- **THEN** the message with that mail's Message-ID SHALL be moved, and no other message SHALL change

#### Scenario: MBX-007.b A message that is gone
- **GIVEN** a mail with a pending `mail.mark_read` proposal, whose message a user then moved away in another mail app
- **WHEN** a user approves the proposal
- **THEN** the action SHALL be `failed` with `message not found`, and no `STORE` SHALL be sent

### Requirement: MBX-008 Failed writes
A write the server refuses SHALL fail only that action, with the server's reply as its error (secrets redacted), and the rest of the run SHALL go on. A run with failed actions SHALL fail, naming the connection, the number of failed actions and the error of the first one.

#### Scenario: MBX-008.a The server refuses a move
- **GIVEN** a server that answers `NO` to `UID MOVE`, and `mail.move` and `mail.mark_read` at `act_with_undo`
- **WHEN** a mail is triaged `noise`
- **THEN** the mail SHALL be marked read, the move SHALL be `failed` with the server's reply, and the run SHALL be `failed` with `imap-test: 1 action failed` and the server's reply

### Requirement: MBX-009 A bridge-like server end to end
With a server that behaves as Proton Bridge does (MIN-013), and the `Proton Bridge` preset's settings, triage and every mailbox action and undo SHALL work, and `All Mail` SHALL never be written to.

#### Scenario: MBX-009.a From triage to undo on a bridge-like server
- **GIVEN** the bridge-like test server of MIN-013 with `Labels/Household` and `Labels/Noise`, a connection with the `Proton Bridge` preset's settings and mailbox actions on, every mailbox tool at `act_with_undo`, and a fake model that triages one mail `noise` and one `fyi` in `Household`
- **WHEN** `mail-sweep` runs, a user puts the second mail away, and then undoes every action
- **THEN** after the run the first message SHALL be read in `Archive` and copied in `Labels/Noise`, and the second unread in `INBOX` and copied in `Labels/Household`; once put away the second SHALL be read in `Archive`; after the undo both SHALL be unread in `INBOX` only; every command SHALL have been in the MBX-001 set; and no writing command SHALL have named `All Mail`
