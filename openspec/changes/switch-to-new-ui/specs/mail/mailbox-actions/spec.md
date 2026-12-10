## MODIFIED Requirements

### Requirement: MBX-002 The mailbox tools
The `mail` module SHALL declare the tools `mail.mark_read`, `mail.label` and `mail.move` with the effect class `external_reversible`, and `mail.create_mailbox` with `external_irreversible` (AUT-001). All four SHALL start at `suggest` in every scope. Each acts on one mail in one connection, and each reversible tool SHALL have an inverse (ACT-005).

#### Scenario: MBX-002.a The tools and their defaults
- **WHEN** the tools are listed
- **THEN** the four tools SHALL be there with their effect classes, and each SHALL be at `suggest` in a new scope

### Requirement: MBX-004 Labels
`mail.label` SHALL add a label to a mail, as the connection's label mode says (CON-012): as an IMAP keyword, or by `UID COPY` into the label mailbox under the label prefix. Its inverse SHALL remove the keyword, or `UID MOVE` the label copy back to the mailbox the message is in now. Label mailboxes need `MOVE` and `UIDPLUS`; without what its mode needs, `mail.label` SHALL be unavailable with the reason.

#### Scenario: MBX-004.a A keyword label
- **GIVEN** a connection with label mode `keywords`, on a server that allows new keywords, and `mail.label` at `act_with_undo`
- **WHEN** a mail in `Household` is triaged `action`, and a user then undoes the label `Action`
- **THEN** the message SHALL carry keywords for `Household` and `Action`, and after the undo only the one for `Household`

#### Scenario: MBX-004.b A label mailbox
- **GIVEN** a connection with label mode `label mailboxes` and prefix `Labels/`, a server where `Labels/Household` exists, and `mail.label` at `act_with_undo`
- **WHEN** a mail in `Household` is triaged `fyi`, moved to the completed folder, and a user then undoes the label
- **THEN** `Labels/Household` SHALL have held a copy after the label step, and after the undo it SHALL hold none while the message stays in the completed folder

#### Scenario: MBX-004.c A server that can't keep keywords
- **GIVEN** a connection with label mode `keywords` on a server whose `PERMANENTFLAGS` do not allow new keywords
- **WHEN** a mail is triaged `action`
- **THEN** no label action SHALL be requested, and the connection check SHALL report that this server can't keep labels as keywords

