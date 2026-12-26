## ADDED Requirements

### Requirement: USR-015 The logbook
The logbook SHALL list what changed in autodo itself and what people did: the audit events of settings, connections, logins, logouts, users and recovery, of a person's own changes to mail, papers, todos and what autodo knows, and the backups. Each line SHALL carry its time, its actor, its kind (`settings`, `connections`, `logins`, `backups` or `items`) and what happened as a code with its facts, and SHALL be written in the user's language. A line SHALL never show a password, key or other secret.

#### Scenario: USR-015.a Listing events
- **GIVEN** `alex` logged in, added `sam` and changed the LAN setting
- **WHEN** `alex` opens the Logbook
- **THEN** it SHALL show those three events newest first, each with its time, actor `user:alex`, its kind and a line saying what happened

#### Scenario: USR-015.b In the user's language
- **GIVEN** the language `nl`, and `alex` added the todo `Pay the rent`
- **WHEN** `alex` opens the Logbook
- **THEN** the line SHALL say in Dutch that `alex` added the todo `Pay the rent`, and no line SHALL be shown as an English sentence

### Requirement: USR-016 One line a day for what repeats
The backups made on one day SHALL be one logbook line with their number and the time of the last one, and so SHALL the backups that did not work, and the fetches of one user's calendar feed by one client. Days SHALL be the days of the user's time zone.

#### Scenario: USR-016.a Backups of a day
- **GIVEN** 9 backups made yesterday, the last at `21:00`, one that did not work, and 4 made today
- **WHEN** a user opens the Logbook
- **THEN** yesterday SHALL have one line for 9 backups with `21:00` and one for the backup that did not work, and today one line for 4

#### Scenario: USR-016.b Calendar fetches of a day
- **GIVEN** a calendar app fetched the feed of `alex` 11 times today, and another app fetched it once
- **WHEN** a user opens the Logbook
- **THEN** today SHALL have one line for the 11 fetches and one for the other app

### Requirement: USR-017 Going back in the logbook
The logbook SHALL be given in whole days, newest first, with where the older days start while there are any, and SHALL be filterable by kind over all of it, not only over the days shown.

#### Scenario: USR-017.a A busy day hides nothing
- **GIVEN** a login two days ago, and since then more events of `alex` on mails than one answer holds
- **WHEN** a user asks for the kind `logins`
- **THEN** the login SHALL be in the first answer

#### Scenario: USR-017.b No day is cut in two
- **GIVEN** more events than one answer holds, spread over three days
- **WHEN** the older days are asked for until there are none
- **THEN** each day SHALL come in one answer, and every event SHALL have come once

### Requirement: USR-018 What the logbook leaves out
What autodo did or proposed with an item SHALL NOT be a line in the logbook, since the receipt has it (ACT-009). The audit log itself SHALL keep every event. Every code an audit event can have SHALL have one kind or be left out by name.

#### Scenario: USR-018.a autodo's own work is not repeated
- **GIVEN** the assistant filed 14 mails on its own and proposed a rename, and `alex` said no to the rename
- **WHEN** `alex` opens the Logbook
- **THEN** it SHALL have a line for `alex` saying no, and none for the 14 mails or for the proposal, and the audit log SHALL still hold an event for each

#### Scenario: USR-018.b Every code has its place
- **WHEN** the codes an audit event can have are compared with the logbook's kinds
- **THEN** every code SHALL have exactly one kind or be named as left out

## REMOVED Requirements

### Requirement: USR-009 Changes in This installation
**Reason**: the list moves to a section of its own, the Logbook, without autodo's own work and without its limit of 100 events (USR-015 to USR-018).
**Migration**: none.
