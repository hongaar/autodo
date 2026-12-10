## ADDED Requirements

### Requirement: CFG-007 The Back office home
The Back office (`/next/office`, opened from your menu, UIX-027) SHALL use the plain `sheet` background with no area paper and no rail, and offer "Back to Today". It SHALL list seven sections in this order: What I did, What I may do, What I know, Connections, Privacy, This computer, Settings, each with one state line that the API works out from data the instance already keeps.

#### Scenario: CFG-007.a State at a glance
- **GIVEN** an instance with 38 actions applied since yesterday and none undone, the mailbox `alex@example.com` reachable and `studio@example.com` needing a new sign-in, and 3 settings that differ from their defaults
- **WHEN** `alex` opens the Back office from the avatar menu
- **THEN** the seven sections SHALL be listed in order, What I did SHALL say 38 things since yesterday and nothing put back, Connections SHALL say that one mailbox needs you, and Settings SHALL say that 3 settings differ from how they came

#### Scenario: CFG-007.b Plain and apart from the daily app
- **GIVEN** the area `Household` chosen in the area switch
- **WHEN** a user opens the Back office on a phone and on a wide screen
- **THEN** the page SHALL have the `sheet` background and no area paper, the bottom bar and the rail SHALL NOT be shown, the sections SHALL be a list on the phone and a menu on the left on the wide screen, and "Back to Today" SHALL return to Today with `Household` still chosen

### Requirement: CFG-008 What I did
What I did SHALL list every action of the action log, newest first, grouped by day, each with its time, place (Mail, Papers or Money), whether it was done on my own or after asking, "Why?" that unfolds the reason, and "Put it back" where the action can be undone (ACT-005). Filters for place and for how SHALL narrow the list.

#### Scenario: CFG-008.a Filtering by place and by how
- **GIVEN** three Mail actions applied on autodo's own, one Mail action applied after a user approved it, and two Money actions
- **WHEN** a user picks Mail and then "After asking"
- **THEN** the list SHALL show only that one Mail action, marked "after asking"

#### Scenario: CFG-008.b Why and put it back
- **GIVEN** an applied `example.tag` action with the reason `A rule you confirmed`
- **WHEN** a user presses "Why?" and then "Put it back"
- **THEN** the reason SHALL unfold in place, the action SHALL become `undone` by that user, the line SHALL be struck through with the stamp "Put back" and an Undo, and the receipt SHALL show the same state

#### Scenario: CFG-008.c Nothing to put back
- **GIVEN** an applied action of an `external_irreversible` test tool
- **WHEN** a user opens What I did
- **THEN** its line SHALL say that it cannot be put back and SHALL offer no "Put it back"

### Requirement: CFG-009 What I may do
What I may do SHALL show the trust setting on top with its three positions and a sentence for the chosen one, then every kind of action grouped by Mail, Papers and Money with its level in words. It SHALL show and set the levels that the autonomy change of #199 defines, and SHALL NOT allow a level that change or AUT-005 forbids.

#### Scenario: CFG-009.a A kind set by hand
- **GIVEN** the trust setting at "I act when I am sure" and the kind "File a mail in a folder" following it
- **WHEN** a user sets that kind to "I ask first"
- **THEN** the row SHALL be marked "By hand" with a reset, the section's state line SHALL count it, and pressing reset SHALL make it follow the trust setting again

#### Scenario: CFG-009.b Locked kinds
- **GIVEN** a kind whose effect cannot be undone and the kind for paying or moving money
- **WHEN** a user opens What I may do
- **THEN** the first SHALL show a lock, "I always ask" and its reason, the second SHALL show a lock and "I never do this", neither SHALL offer a choice, and a request to the API to change either SHALL be refused with nothing stored

#### Scenario: CFG-009.c Same value as Settings
- **WHEN** a user changes the trust setting in What I may do
- **THEN** Settings SHALL show the new value, and the audit log SHALL record the change

### Requirement: CFG-010 What I know
What I know SHALL show three lists, People and things, Rules and Facts, each item with its area. Every item SHALL say where it comes from (a paper, "you told me", or learned from what you did) and offer "Forget this" with Undo. A field "Tell me something to remember" SHALL add a fact with the source `user` to the chosen area, or to the default area when All areas is chosen (SCP-011). Every change SHALL be audited (MEM-013).

#### Scenario: CFG-010.a Where it comes from
- **GIVEN** a fact added by `alex`, a rule accepted from a `memory.update` proposal, and a fact read from the paper `Eneco, contract 2026`
- **WHEN** a user opens What I know
- **THEN** the first SHALL say "you told me", the second SHALL say it was learned and link to the actions it was learned from, and the third SHALL link to that paper

#### Scenario: CFG-010.b Forget and undo
- **WHEN** a user presses "Forget this" on a fact and then Undo
- **THEN** the fact SHALL first be struck through with the stamp "Forgotten" and no longer be used in prompts, and after Undo it SHALL be back unchanged, both changes in the audit log

#### Scenario: CFG-010.c Telling autodo something
- **GIVEN** `alex` has the area `Household` chosen
- **WHEN** `alex` types `The bins go out on Tuesday` in "Tell me something to remember" and presses Enter
- **THEN** a fact with that text and source `user` SHALL be stored in `Household`, shown at the top of Facts with the stamp "Remembered"

#### Scenario: CFG-010.d Telling autodo something in All areas
- **GIVEN** the areas `Household`, the default, and `Business`, with All areas chosen
- **WHEN** `alex` tells autodo `The bins go out on Tuesday`
- **THEN** the fact SHALL be stored in `Household` without asking which area

### Requirement: CFG-011 Connections
Connections SHALL list mailboxes, bank accounts, AI models, and papers and backups. Each row SHALL have a state word (Fine or Needs you) and at most one action of its own. Adding a mailbox or an AI model SHALL open from a button. Every ability of the old connection, cloud storage and file inbox pages SHALL be reachable from a row.

#### Scenario: CFG-011.a A mailbox that needs you
- **GIVEN** the mail connection `studio@example.com` whose last sign-in was refused
- **WHEN** a user opens Connections
- **THEN** its row SHALL say "Needs you" with the one action "Sign in again", and the other mailbox SHALL say "Fine" with no action

#### Scenario: CFG-011.b Adding from a button
- **WHEN** a user presses "Add a mailbox" and then "Add an AI model"
- **THEN** each SHALL open the form for it in a sheet, with the presets of CON-011 and the address finder of UIX-009, and no form SHALL be shown before its button is pressed

#### Scenario: CFG-011.c Papers and backups
- **GIVEN** cloud storage on a fake Google Drive, last synced today at 03:00
- **WHEN** a user opens Connections
- **THEN** papers and backups SHALL say that the data is kept on this computer with an encrypted copy in Google Drive, last made at 03:00, and the cloud storage abilities of CFG-006 SHALL open from that row

#### Scenario: CFG-011.d The bank
- **GIVEN** a ledger account `Fakebank, current account` whose last statement file is from 8 December
- **WHEN** a user opens Connections
- **THEN** the bank row SHALL name it, say that statements come in as files and that autodo can only look, and give the date of the last statement

### Requirement: CFG-012 Privacy
Privacy SHALL say this month's AI cost against the monthly limit (LLM-008), show *Hide names first* (RED-004) as a switch, list what was sent last, and list what never leaves this computer. The switch SHALL say that hard identifiers are always masked, whatever its position.

#### Scenario: CFG-012.a Cost against the limit
- **GIVEN** a monthly limit of `10.00` and `3.12` spent this calendar month
- **WHEN** a user opens Privacy
- **THEN** it SHALL state 3.12 of 10 spent, and that at the limit autodo stops sending and says so on Today

#### Scenario: CFG-012.b The masking switch
- **WHEN** a user turns the masking switch off
- **THEN** the defaults SHALL hold *Don't hide names* as in RED-004.b, the switch SHALL say that names now leave unmasked while IBANs, BSNs and other hard identifiers stay masked, and the audit log SHALL record the change

#### Scenario: CFG-012.c What was sent, without the text
- **GIVEN** a cloud call of the workload `mail.summarise` that sent the fields `subject` and `body`, with 6 entities masked
- **WHEN** a user unfolds it in "What was sent last"
- **THEN** it SHALL show the time, the task in words, the fields sent and the count of masked items, and SHALL NOT show any input or output text

### Requirement: CFG-013 This computer
This computer SHALL show the instance name, the address to open it at, whether the home network can reach it, the certificate with its end date and its CA download, the running version with "Check now" while the release check is on, the health checks (HLT-007), who can log in, and the audit log.

#### Scenario: CFG-013.a Check now
- **GIVEN** the release check is on, `0.9.2` runs, and a fake `autodo.now` lists `0.9.2` as newest
- **WHEN** a user presses "Check now"
- **THEN** one check SHALL run (REL-019), and the row SHALL show the stamp "Up to date" with the time of the check

#### Scenario: CFG-013.b No check while it is off
- **GIVEN** the release check is off
- **WHEN** a user opens This computer
- **THEN** no "Check now" SHALL be offered, the row SHALL say the check is off with a way to turn it on, and the fake `autodo.now` SHALL have received nothing

#### Scenario: CFG-013.c Health in sentences
- **GIVEN** one warning check and the others fine
- **WHEN** a user opens This computer
- **THEN** every check SHALL be listed with Fine or Needs you, its summary and its fix hint, and the warning SHALL come first

### Requirement: CFG-014 Nothing is lost
Every administrative ability of the old Assistant, Settings and System status pages SHALL be reachable in the new frontend from one Back office section, as listed in this change's design.

#### Scenario: CFG-014.a Every old page has a place
- **WHEN** the test suite walks the list of old administrative pages and their abilities
- **THEN** each ability SHALL be offered by an API endpoint that one Back office section uses, and no entry of the list SHALL be without a section

### Requirement: CFG-015 The Back office API keeps secrets out
No Back office endpoint SHALL return a password, API key, session or token, recovery key or vault material, also not masked or shortened (CON-003).

#### Scenario: CFG-015.a Secrets never in an answer
- **GIVEN** a model connection saved with the key `sk-test-0123456789abcdef` and a mail connection saved with a synthetic password
- **WHEN** a user requests every Back office endpoint
- **THEN** no answer SHALL contain either secret or any part of six or more of its characters
