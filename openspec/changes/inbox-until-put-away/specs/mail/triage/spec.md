## ADDED Requirements

### Requirement: MTR-063 The mailbox follows what is put away
When tidying is on (CON-012), putting away a mail that is in `INBOX` (MTR-023) SHALL mark it read and move it to the completed folder, applied at once as the user's own actions (AUT-004), whatever the scope's autonomy. Undoing SHALL undo those actions too. With tidying off, nothing SHALL change in the mailbox.

#### Scenario: MTR-063.a Tidying is off
- **GIVEN** an `fyi` mail in `INBOX` of a connection with tidying off
- **WHEN** `alex` puts it away
- **THEN** it SHALL be in `put_away`, and the server SHALL have received no writing command

### Requirement: MTR-064 Putting away when the mailbox can't follow
Putting a mail away (MTR-023) SHALL never fail because of its mailbox. When the server can't be reached, the mailbox actions SHALL be applied on the next `mail-sweep` that reaches it, unless the mail was taken back before. A mail that is no longer in `INBOX` SHALL be put away without a mailbox action.

#### Scenario: MTR-064.a The server can't be reached
- **GIVEN** two `fyi` mails in `INBOX`, tidying on, and a mail server that is down
- **WHEN** `alex` puts both away, takes the second back, and `mail-sweep` runs once the server is up again
- **THEN** both SHALL have been in `put_away` at once, and after the run the first SHALL be read in the completed folder and the second SHALL be in `INBOX`

#### Scenario: MTR-064.b Already moved out of the inbox
- **GIVEN** an `fyi` mail that is in the completed folder and not in `INBOX`, and another that a user moved out of `INBOX` in another mail app after the last sweep
- **WHEN** `alex` puts both away
- **THEN** both SHALL be in `put_away`, neither SHALL have a failed action, and the server SHALL have received no `STORE` or `MOVE`

## MODIFIED Requirements

### Requirement: MTR-006 The end state of each category
When mailbox actions are on (CON-012), a categorised `INBOX` mail SHALL lead to requests of the mailbox tools (MBX) for its scope, under that scope's autonomy (AUT-013): `noise`: mark read, move to the noise folder; `fyi`: scope label; `action`: scope label and `Action` label; `document`: scope label and `Document` label. Mail that is not `noise` SHALL stay in `INBOX`, read or unread as it is, until it is put away (MTR-012, MTR-023).

#### Scenario: MTR-006.a Noise
- **GIVEN** mailbox actions on, `mail.mark_read` and `mail.move` at `act_with_undo` in `Household`
- **WHEN** a mail in `Household` is triaged `noise`
- **THEN** it SHALL be marked read and moved to the noise folder, and both actions SHALL be in the action log with the triage reason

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
- **GIVEN** a mail triaged `noise` and moved to the noise folder by an applied `mail.move`
- **WHEN** a user moves it back to `INBOX` in another mail app, and `mail-sweep` runs
- **THEN** its scope SHALL get an episode `corrected` naming the mail, the mail SHALL be imported once only, and no new action SHALL be requested for it

#### Scenario: MTR-013.b Moved back after the user put it away
- **GIVEN** an `fyi` mail that `alex` put away, which moved it to the completed folder (MTR-063)
- **WHEN** a user moves it back to `INBOX` in another mail app, and `mail-sweep` runs
- **THEN** no episode `corrected` SHALL be recorded, and no new action SHALL be requested for it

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

### Requirement: MTR-028 Moving a mail to another area
The Mail API SHALL move a mail to another area (SCP-006), undoable. Its pending mailbox proposals SHALL be rejected, and when mailbox actions are on (CON-012) the proposals of its category in the new area SHALL be requested under that area's autonomy (MTR-006). Mailbox actions already applied SHALL stay; a user puts them back from the receipt (ACT-011).

#### Scenario: MTR-028.a Mailbox proposals follow the area
- **GIVEN** mailbox actions on, a mail in `Household` triaged `document` with an applied label `Household` and a pending proposal for the label `Document`, and every mailbox tool at `suggest` in `Example BV`
- **WHEN** `alex` moves it to `Example BV`
- **THEN** the pending proposal SHALL be `rejected`, proposals for the labels `Example BV` and `Document` SHALL be pending in `Example BV`, and the applied label `Household` SHALL stay
