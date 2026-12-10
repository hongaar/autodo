# platform/settings-ui Specification

## Purpose

Makes every setting and administrative action of an instance available in the web UI, from claiming a fresh container with the setup wizard to the settings pages used afterwards, so nobody has to edit a file or run a command beyond starting the container (constitution P14).

## Requirements

### Requirement: CFG-001 Setup wizard steps
After a valid setup token (CTR-008), `/setup` SHALL ask to start fresh or use existing data. Fresh: machine name and language (LNG-001), first user, recovery sheet (VLT-006), cloud storage (STO-005, STO-006), updates (REL-017), done. Existing: cloud storage and vault folder, machine name and language, unlocking (SHR-001), done. Going back keeps entries except secrets. Nothing SHALL be written to `/state` or storage before the recovery sheet is confirmed or the existing data is verified.

#### Scenario: CFG-001.a A fresh instance is set up in the browser
- **GIVEN** a fresh container with an empty `/state`
- **WHEN** a user enters the token from the log, chooses `Start fresh`, enters the name `alex-laptop`, the user `alex` with a valid password, confirms the recovery sheet, connects a fake Google Drive on the cloud storage step, and keeps the release check on at the updates step
- **THEN** the vault, the database and the storage folder SHALL be created, the first `sync` run SHALL start, the release check SHALL be on, `alex` SHALL be logged in on the home page, `/setup` SHALL answer `404`, and no file SHALL have been edited by hand

#### Scenario: CFG-001.b Abandoned wizard writes nothing
- **WHEN** a user stops after the first-user step, or after picking a vault folder of existing data, and the instance restarts
- **THEN** `/state` SHALL hold no vault, database, storage folder or cloud sign-in, a new token SHALL be printed, and the wizard SHALL start from the token step

#### Scenario: CFG-001.c Steps cannot be skipped
- **WHEN** a client posts to a later step before completing the earlier ones, or without the wizard's cookie
- **THEN** it SHALL be sent back to the first incomplete step and nothing SHALL be stored

#### Scenario: CFG-001.d Choosing Dutch in the wizard
- **GIVEN** a fresh container and a browser that prefers `en-GB`
- **WHEN** a user enters the token, the name `alex-laptop`, chooses `Nederlands`, and finishes the wizard
- **THEN** every step after the first SHALL be in Dutch, the recovery sheet SHALL be in Dutch, and the instance settings SHALL store the language `nl`

### Requirement: CFG-003 Instance settings page
A logged-in user SHALL be able to change, on the `Name and home network` page under Settings › This computer, the instance name (USR-008), the language (LNG-001), LAN access (CTR-005) and the extra certificate host names (CTR-004). Each change SHALL be validated, stored in `/state` and recorded in the audit log. LAN access and the language SHALL take effect for the next request. A host name change SHALL say that it takes effect after a restart.

#### Scenario: CFG-003.a LAN access from the UI
- **GIVEN** LAN access is off and a client at `192.168.1.20` gets `403 Forbidden`
- **WHEN** a logged-in user turns LAN access on
- **THEN** the next request from `192.168.1.20` SHALL be handled normally, and the audit log SHALL record the change

#### Scenario: CFG-003.b Host names from the UI
- **WHEN** a user adds `autodo.example.com` and `192.168.1.20` as host names and the instance restarts
- **THEN** the page SHALL have said a restart is needed, and after the restart the server certificate SHALL name both

#### Scenario: CFG-003.c Invalid values are refused
- **WHEN** a user submits an empty instance name, a name longer than 64 characters, or a host name that is neither a valid DNS name nor an IP address
- **THEN** the page SHALL name the problem and nothing SHALL change

#### Scenario: CFG-003.d Changing the language
- **GIVEN** an English instance
- **WHEN** a logged-in user chooses `Nederlands` on the `Name and home network` page and saves
- **THEN** the confirmation and every next page SHALL be in Dutch, and the audit log SHALL record the change from `en` to `nl`

### Requirement: CFG-005 Settings home
The Settings page SHALL list every Settings page under its group, each with one line on its current state from data the instance already keeps (appearance, who can log in, AI models and mailboxes with their reachability, the cloud storage driver and its last successful sync, whether the home network is open, the system status in a word and an icon). It SHALL say that what the assistant may do and what was sent to AI services are on the Assistant page.

#### Scenario: CFG-005.a State at a glance
- **GIVEN** users `alex` and `sam`, the model connection `laptop-ollama` not tested yet, the mailbox `home-mail` reachable, no cloud storage and LAN access off
- **WHEN** `alex` opens Settings
- **THEN** the page SHALL name `alex` and `sam`, `laptop-ollama` as not tested yet, `home-mail` as reachable, that no cloud storage is connected, and that only this computer can open autodo, and SHALL link to the Assistant page

### Requirement: CFG-006 Cloud storage page
The `Cloud storage` page SHALL show where the data is kept (STO-004), the driver and account, the last sync, the lease with every sharing instance and its heartbeat, any branches (SHR-008), and the warnings of STO-005 and STO-012. A logged-in user SHALL be able to connect, sync, disconnect, release, request or take over the lease, resolve a fork, and replace this computer's data (SHR-011). Each change SHALL be audited.

#### Scenario: CFG-006.a Connecting from the page
- **GIVEN** an instance set up without cloud storage
- **WHEN** a user connects a fake Google Drive on the `Cloud storage` page
- **THEN** the page SHALL show Google Drive with the account and `not synced yet` until the first `sync` run finishes and then its time, and the audit log SHALL record the connection

#### Scenario: CFG-006.b One driver at a time
- **GIVEN** Proton Drive is connected
- **WHEN** a user opens the `Cloud storage` page
- **THEN** it SHALL offer no second driver, and SHALL say that switching means disconnecting first

#### Scenario: CFG-006.c Old address still works
- **WHEN** a logged-in user opens `/settings/backups`
- **THEN** they SHALL be redirected to the `Cloud storage` page

#### Scenario: CFG-006.d Instances sharing the folder
- **GIVEN** a holder `alex-laptop` and a reader `sam-laptop`
- **WHEN** a user opens the `Cloud storage` page on `sam-laptop`
- **THEN** it SHALL list both machines with their user, their lease state and their last heartbeat, and SHALL offer `Request handover` and no `Release`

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

### Requirement: CFG-016 Settings, the short list
The Settings section of the Back office SHALL open on the short list: about a dozen sentences under You, Areas, Trust, Today, Look and Cost, each with its setting's control inside the sentence. A choice SHALL show all its options as pills. A refused value SHALL be shown in a line under its sentence that says what was kept. A sentence whose setting is not registered SHALL NOT be shown.

#### Scenario: CFG-016.a A choice as pills
- **WHEN** a user opens Settings
- **THEN** the sentence for `look.night_shift` SHALL show "Follow this device", "Always" and "Never" as pills with the current one filled, and pressing "Always" SHALL set it at once without a Save button

#### Scenario: CFG-016.b A refused number
- **GIVEN** the setting behind "\"Soon\" means the next … days" has range 2 to 30 and value `7`
- **WHEN** a user types `45` in its field and leaves it
- **THEN** a line in stamp red under the sentence SHALL say it has to be from 2 to 30 and that 7 was kept, and the value SHALL stay `7`

#### Scenario: CFG-016.c Only registered settings
- **GIVEN** a build in which no slice has registered `today.soon_days`
- **WHEN** a user opens Settings
- **THEN** the Today group SHALL NOT show the sentence about "soon", and the other sentences SHALL be shown

### Requirement: CFG-017 All settings
All settings SHALL show every setting in one table grouped by group, each row with its name, help, key and the control for its type. Search SHALL match names, help and keys. A changed row SHALL be marked "Changed" with a reset, and "Changed only (n)" SHALL filter to those. A refused value SHALL be shown next to its field.

#### Scenario: CFG-017.a Search covers keys and help
- **WHEN** a user types `minutes` and then `newsletter` in the search
- **THEN** the first SHALL list `mail.check_minutes` by its key, the second SHALL list every setting whose name or help holds the word, and the count line SHALL say how many of all settings are shown

#### Scenario: CFG-017.b Changed only and reset
- **GIVEN** three settings that differ from their defaults
- **WHEN** a user presses "Changed only (3)" and then the reset of one row
- **THEN** the table SHALL show those three rows, then two, with the label "Changed only (2)", and the reset setting SHALL have its default again

#### Scenario: CFG-017.c Same store, every view
- **WHEN** a user changes `look.motion` in All settings and then opens the short list and Edit as text
- **THEN** both SHALL show the new value

### Requirement: CFG-018 Edit as text
Edit as text SHALL show the text of SET-007 in an editor with line numbers, check it while the user types, colour the numbers of wrong lines in stamp red and list each with its reason and any suggestion. Save SHALL be disabled until every line is valid and something changes, and SHALL then say how many settings change.

#### Scenario: CFG-018.a A wrong line blocks Save
- **WHEN** a user changes line 12 to `mail.check_minute = 20`
- **THEN** the number 12 SHALL turn stamp red, a box SHALL say that line 12 names an unknown setting and suggest `mail.check_minutes`, and Save SHALL be disabled

#### Scenario: CFG-018.b Saving
- **WHEN** the user corrects the key and presses Save
- **THEN** before saving the page SHALL say that one setting changes, and after saving All settings SHALL show `mail.check_minutes` as `20`, marked changed

### Requirement: CFG-019 Change how this works
"Change how this works" on a card, a receipt line or a shelf SHALL open All settings filtered to the settings behind that thing, with a way to show all settings again.

#### Scenario: CFG-019.a From a thing to its settings
- **WHEN** a user opens All settings with the filter `mail.check_minutes,mail.noise_folder`
- **THEN** only those settings that exist SHALL be listed, the page SHALL say it is filtered, and "Show all settings" SHALL remove the filter

### Requirement: CFG-020 Setting up this computer in the new look
With the new frontend on, an unclaimed instance SHALL be set up at `/next/setup` with the steps and rules of CFG-001 and CTR-008, except that cloud storage and updates are asked in First run for a fresh instance. A fresh setup SHALL create one area, `Household` (SCP-011), which can be renamed later in Settings, and end logged in, on First run. Using existing data SHALL end on Today.

#### Scenario: CFG-020.a A fresh instance
- **GIVEN** a fresh container with an empty `/state` and the new frontend on
- **WHEN** a user enters the token from the log, chooses to start fresh, enters the name `alex-laptop` and English, the user `alex` with a valid password, and confirms the recovery sheet
- **THEN** the vault and the database SHALL be created with exactly one area, `Household`, `alex` SHALL be logged in on the hello screen of First run, and `/next/setup` SHALL answer `404`

#### Scenario: CFG-020.b Nothing before the recovery sheet
- **WHEN** a user stops after entering the user `alex` and the instance restarts
- **THEN** `/state` SHALL hold no vault and no database, and `/next/setup` SHALL start again from the token

#### Scenario: CFG-020.c Existing data
- **GIVEN** a fake Google Drive holding the vault of another instance
- **WHEN** a user sets up with existing data, connects that drive, picks the vault and unlocks it
- **THEN** the user SHALL land on Today, and First run SHALL NOT be offered

### Requirement: CFG-021 Logging in, in the new look
With the new frontend on, the login and the recovery from the login page SHALL be in the new look, with the rules of USR-004, USR-005 and VLT-005 unchanged, and SHALL return to the `/next/` page the user asked for.

#### Scenario: CFG-021.a Back where you were
- **GIVEN** a user without a session who opens `/next/money`
- **WHEN** the user logs in on the new login page
- **THEN** the browser SHALL show `/next/money`, and five wrong passwords in a row SHALL lock the name as USR-004 says

### Requirement: CFG-022 First run comes once
First run SHALL be shown to the user who set up a fresh instance, starting at hello, until its first report is reached. Leaving it halfway SHALL bring that user back to the first unanswered step at the next login. Other users and later logins SHALL go to Today.

#### Scenario: CFG-022.a Coming back halfway
- **GIVEN** `alex` set up a fresh instance and answered the first two questions
- **WHEN** `alex` closes the browser and logs in again
- **THEN** First run SHALL open at the next question, with the earlier answers kept

#### Scenario: CFG-022.b Only once
- **GIVEN** `alex` reached the first report
- **WHEN** `alex` logs in again, and `sam`, added later, logs in for the first time
- **THEN** both SHALL land on Today, and `GET /api/firstrun` SHALL say First run is done

#### Scenario: CFG-022.c Back keeps the answers
- **WHEN** a user on the backup question presses Back twice and then Next twice
- **THEN** the name, the language and the mailbox answer SHALL be as they were, and nothing SHALL have been connected twice

### Requirement: CFG-023 What shall I call you
The first question SHALL ask for a name and the language, with the language from setup picked. Next SHALL stay faded and do nothing until the name holds text. The answer SHALL set `you.name` for this user and `you.language` for the instance (#203).

#### Scenario: CFG-023.a A name is needed
- **WHEN** a user presses Next with an empty name, then types `Alex`, picks Nederlands and presses Next
- **THEN** the first press SHALL do nothing, and after the second `you.name` SHALL be `Alex`, `you.language` SHALL be `nl`, and the next question SHALL be in Dutch

### Requirement: CFG-024 Which mail shall I read
The second question SHALL offer the mail presets of CON-011 and ask for the address and app password in place, with the preset's help. It SHALL test the connection (CON-010) before it counts as connected. "Not now" SHALL skip it.

#### Scenario: CFG-024.a Connecting a mailbox
- **GIVEN** a test IMAP server for `alex@example.com`
- **WHEN** a user picks Gmail with the host pointed at the test server, enters the address and a synthetic app password and presses Connect
- **THEN** the mail connection SHALL be tested and saved, the question SHALL show the stamp "Connected", and the API SHALL NOT return the app password

#### Scenario: CFG-024.b Not now
- **WHEN** a user presses "Not now"
- **THEN** no mail connection SHALL exist, the step SHALL show as skipped in the progress, and the next question SHALL open

### Requirement: CFG-025 Which AI shall I use
When no AI model is reachable after the mail question, First run SHALL ask which AI to use, offering a runtime found on this computer (CON-013) or a model added with a key (CON-001), and "Not now". When a model is reachable, the question SHALL NOT be shown.

#### Scenario: CFG-025.a A runtime on this computer
- **GIVEN** no model connection and a fake runtime answering on port `11434` as `host.docker.internal`
- **WHEN** First run reaches the question and the user picks the runtime found here
- **THEN** a model connection with base URL `http://host.docker.internal:11434/v1` SHALL be saved and tested, and the question SHALL show "Connected"

#### Scenario: CFG-025.b Not asked when there is one
- **GIVEN** a reachable model connection
- **WHEN** a user answers the mail question
- **THEN** First run SHALL go to the backup question, and the progress SHALL show six questions

### Requirement: CFG-026 Where shall I keep a backup
The backup question SHALL offer the cloud storage drivers that exist and connect one by signing in at the provider (STO-006), showing what to open while it waits. "Not now" SHALL skip it, and the warning of STO-005 SHALL then stay on Today.

#### Scenario: CFG-026.a Google Drive
- **GIVEN** a fake Google sign-in service and Drive API
- **WHEN** a user picks Google Drive and the fake service approves the code shown
- **THEN** the question SHALL say Google Drive of the account's address is connected, with the stamp "Connected", and a `sync` run SHALL start

#### Scenario: CFG-026.b Not now
- **WHEN** a user presses "Not now"
- **THEN** no cloud storage SHALL be connected, and Today SHALL show that losing this computer loses the data

### Requirement: CFG-027 How much shall I do on my own
The trust question SHALL show the three levels of #199, each with its sentence, with "I act when I am sure" picked and marked as a good start. The answer SHALL set the trust level in the settings store.

#### Scenario: CFG-027.a The default
- **WHEN** a user presses Next on the trust question without picking
- **THEN** the trust level SHALL be "I act when I am sure", and the audit log SHALL record it as the user's answer

### Requirement: CFG-028 Shall I look for new versions
The last question SHALL explain the release check as REL-017 does, with Keep on picked and Turn off. Nothing SHALL be sent until the answer is given.

#### Scenario: CFG-028.a Keep on
- **GIVEN** a recording fake of `autodo.now`
- **WHEN** a user reaches the question, and then presses Next with Keep on picked
- **THEN** the fake SHALL have received nothing before the answer, `updates.release_check` SHALL be on, the answer SHALL be audited, and the first check SHALL run

#### Scenario: CFG-028.b Turn off
- **WHEN** a user picks Turn off and presses Next
- **THEN** the release check SHALL be off, and the fake SHALL receive nothing

### Requirement: CFG-029 The first report
After the last question, First run SHALL start the first mail check and show three lines one by one as it goes, from counts of what was read, filed and put away and what needs the user; then the weather word that Today would show, and "Open Today". Without a mailbox the word SHALL be Foggy, with "Connect a mailbox first".

#### Scenario: CFG-029.a With a mailbox
- **GIVEN** a connected test mailbox with 12 synthetic mails, a fake model, and a fake triage that puts 9 away and asks about 3
- **WHEN** a user answers the last question
- **THEN** the report SHALL show the lines for 12 mails read, 9 put away and 3 that need you, in that order, then the weather word that `GET /api/today` gives, and "Open Today" SHALL open Today

#### Scenario: CFG-029.b Without a mailbox
- **GIVEN** the mail question was skipped
- **WHEN** a user answers the last question
- **THEN** the report SHALL say there is no mailbox yet, the word SHALL be Foggy, and "Connect a mailbox first" SHALL go back to the mail question

### Requirement: CFG-030 Where shall I keep your papers
After the backup question, First run SHALL ask where to keep a readable copy of the papers: in the drive connected for the backup, or in a folder on this computer (ARC-014), each saying that the copy is not encrypted, or "Not now". The drive SHALL be offered only when one is connected; the folder only when `/papers` is mounted, else with the launcher command.

#### Scenario: CFG-030.a In the drive
- **GIVEN** a fake Google Drive connected at the backup question
- **WHEN** the user picks the drive and confirms
- **THEN** `papers.copy_to` SHALL be `drive`, the audit log SHALL record it, and the next question SHALL open

#### Scenario: CFG-030.b No folder mounted
- **GIVEN** no folder mounted at `/papers`
- **WHEN** the user picks a folder on this computer
- **THEN** the question SHALL show the command `autodo papers` with a folder, say that it restarts autodo, and leave `papers.copy_to` at `nowhere`

#### Scenario: CFG-030.c Not now
- **GIVEN** the backup question was skipped
- **WHEN** the papers question opens and the user presses "Not now"
- **THEN** the drive SHALL be offered only as a way back to the backup question, and `papers.copy_to` SHALL stay `nowhere`
