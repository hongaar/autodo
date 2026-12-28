## MODIFIED Requirements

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
`mail.move` SHALL `UID MOVE` a mail's message from `INBOX` to the completed folder or the noise folder; its inverse SHALL move it back to `INBOX`. A server without `MOVE` SHALL get no moves: `mail.move` SHALL be unavailable with the reason, and a move SHALL never be emulated with `COPY`, `\Deleted` or `EXPUNGE`.

#### Scenario: MBX-005.a Move and undo
- **GIVEN** a server whose `Archive` has the attribute `\Archive`, a connection with the completed folder `\Archive`, and `mail.move` at `act_with_undo`
- **WHEN** a mail is triaged `fyi`, and a user puts it away and then undoes the move
- **THEN** the message SHALL be in `Archive` and not in `INBOX` after the move, and back in `INBOX` after the undo, with the mail's locations updated each time

#### Scenario: MBX-005.b No MOVE, no moves
- **GIVEN** a server without the `MOVE` capability and a connection with mailbox actions on
- **WHEN** a mail is triaged `noise`
- **THEN** no move SHALL be requested, the server SHALL receive no `COPY`, `STORE` of `\Deleted` or `EXPUNGE`, and the connection test SHALL say `moves not supported`

### Requirement: MBX-009 A bridge-like server end to end
With a server that behaves as Proton Bridge does (MIN-013), and the `Proton Bridge` preset's settings, triage and every mailbox action and undo SHALL work, and `All Mail` SHALL never be written to.

#### Scenario: MBX-009.a From triage to undo on a bridge-like server
- **GIVEN** the bridge-like test server of MIN-013 with `Labels/Household` and `Folders/Noise`, a connection with the `Proton Bridge` preset's settings and mailbox actions on, every mailbox tool at `act_with_undo`, and a fake model that triages one mail `noise` and one `fyi` in `Household`
- **WHEN** `mail-sweep` runs, a user puts the second mail away, and then undoes every action
- **THEN** after the run the first message SHALL be read in `Folders/Noise`, and the second unread in `INBOX` and copied in `Labels/Household`; once put away the second SHALL be read in `Archive`; after the undo both SHALL be unread in `INBOX` only; every command SHALL have been in the MBX-001 set; and no writing command SHALL have named `All Mail`
