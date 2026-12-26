# platform/settings-ui Specification

## Purpose

Makes every setting and administrative action of an instance available in the web UI, from claiming a fresh container with the setup wizard to the settings pages used afterwards, so nobody has to edit a file or run a command beyond starting the container (constitution P14).

## Requirements

### Requirement: CFG-007 The Back office home
The Back office (`/office`, opened from your menu, UIX-027) SHALL use the plain `sheet` background with no area paper and no rail, and offer "Back to Today". It SHALL list nine sections in this order: What I may do, What I know, Connections, Areas, Regional settings, Privacy, This installation, Logbook, Settings, each with one state line that the API works out from data the instance already keeps.

#### Scenario: CFG-007.a State at a glance
- **GIVEN** an instance with 12 logbook lines since yesterday, the last one today at `11:36`, the mailbox `alex@example.com` reachable and `studio@example.com` needing a new sign-in, and 3 settings that differ from their defaults
- **WHEN** `alex` opens the Back office from the avatar menu
- **THEN** the nine sections SHALL be listed in order, Logbook SHALL say 12 lines since yesterday and when the last one was, Connections SHALL say that one mailbox needs you, and Settings SHALL say that 3 settings differ from how they came

#### Scenario: CFG-007.b Plain and apart from the daily app
- **GIVEN** the area `Household` chosen in the area switch
- **WHEN** a user opens the Back office on a phone and on a wide screen
- **THEN** the page SHALL have the `sheet` background and no area paper, the bottom bar and the rail SHALL NOT be shown, the sections SHALL be a list on the phone and a menu on the left on the wide screen, and "Back to Today" SHALL return to Today with `Household` still chosen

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
What I know SHALL show three lists, People and things, Rules and Facts, each item with its area. Every item SHALL say where it comes from (a paper, "you told me", or learned from what you did) and offer "Forget this" with Undo. A field "Tell me something to remember" SHALL add a fact with the source `user` to the chosen area, or to the default area when All areas is chosen (SCP-011). Every change SHALL be audited (MEM-014).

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
Connections SHALL list mailboxes, bank accounts, the AI part, AI services, cloud storage, papers and backups. Each row SHALL have a state word and at most one action of its own. The AI part SHALL show the chosen model (LLM-020), searching by meaning (LLM-021) and *Hide names first* (RED-011), each On or Off where it can be off. Adding, changing and choosing SHALL open in a side sheet. A stored password or key SHALL never be shown or sent to the browser. An empty group SHALL say so.

#### Scenario: CFG-011.a A mailbox that needs you
- **GIVEN** the mail connection `studio@example.com` whose last sign-in was refused
- **WHEN** a user opens Connections
- **THEN** its row SHALL say "Needs you" with the one action "Sign in again", and the other mailbox SHALL say "Fine" with no action

#### Scenario: CFG-011.b Adding from a button
- **WHEN** a user presses "Add a mailbox" and then "Add an AI service"
- **THEN** each SHALL open its sheet: the mailbox one with the presets of CON-011, the AI one offering OpenRouter (CON-017), Anthropic and OpenAI (CON-018), and LM Studio and Ollama found on this computer (CON-013), and no form SHALL be shown before its button is pressed

#### Scenario: CFG-011.c Papers and backups
- **GIVEN** cloud storage on a fake Google Drive, last synced today at 03:00
- **WHEN** a user opens Connections
- **THEN** the Cloud storage group SHALL list Google Drive with its account, and the backup row SHALL say that an
  encrypted copy is kept in Google Drive, last made at 03:00, with `Make one now` and `Change`

#### Scenario: CFG-011.d The bank
- **GIVEN** a ledger account `Fakebank, current account` whose last statement file is from 8 December
- **WHEN** a user opens Connections
- **THEN** the bank row SHALL name it, say that statements come in as files and that autodo can only look, and give the date of the last statement

#### Scenario: CFG-011.e Changing a mailbox
- **GIVEN** the mail connection `studio@example.com` on `imap.example.com`
- **WHEN** a user presses `Change` on its row and then `Change the sign-in`
- **THEN** a sheet SHALL open with its address, server and port filled in and an empty password field, and the stored password SHALL NOT be in any answer
- **AND WHEN** the user changes the server and saves with the password field empty
- **THEN** the mailbox SHALL keep its password, use the new server, be tested again, and the audit log SHALL record the change

#### Scenario: CFG-011.f Changing an AI model
- **GIVEN** an `anthropic` service with a key
- **WHEN** a user presses `Change the key` on its row and pastes a new key that the fake provider accepts
- **THEN** the service SHALL use the new key, the old key SHALL keep working until the new one checks out, no key SHALL be in any answer, and the audit log SHALL record the change

#### Scenario: CFG-011.g No bank yet
- **GIVEN** no ledger account
- **WHEN** a user opens Connections
- **THEN** the Bank group SHALL say there is no bank yet, offer `Connect a bank` (CON-025), and say that a bank statement put in Papers is read too

#### Scenario: CFG-011.h A copy that failed
- **GIVEN** cloud storage whose last sync failed
- **WHEN** a user opens Connections
- **THEN** papers and backups SHALL say "Needs you" with the one action `Try again`, which starts the sync

#### Scenario: CFG-011.i Choosing the model
- **GIVEN** the services `Anthropic` with `model-a` and `model-b` priced from the price list, and `LM Studio` on this computer with `chat-7b` and `embed-small`
- **WHEN** a user presses `Choose another model` and picks `chat-7b`
- **THEN** the sheet SHALL have offered the three chat models grouped by service, `chat-7b` marked as on this computer and free and the others with their price; the model row SHALL then name `chat-7b`; and the sheet for searching by meaning SHALL offer only `embed-small`

#### Scenario: CFG-011.j A service's own models
- **GIVEN** `LM Studio` on this computer with `chat-7b` and `embed-small`
- **WHEN** a user presses `Its models` on the LM Studio row
- **THEN** a sheet SHALL list `chat-7b` under "For my work" and `embed-small` under "For searching by meaning", each with `Use this` or "In use"

#### Scenario: CFG-011.k Searching by meaning off
- **GIVEN** a chosen embedding model
- **WHEN** a user presses `Turn off` on the searching-by-meaning row
- **THEN** the row SHALL say Off and that Find looks for words only, `ai.embedding_model` SHALL be empty, and `Turn on` SHALL open the sheet to choose one

### Requirement: CFG-012 Privacy
Privacy SHALL say this month's AI cost against the monthly limit (LLM-008), with a way to change the limit in Connections, show *Hide names first* (RED-011) with its state and a way to change it in Connections, say that identifiers such as IBANs are always hidden (RED-001), list what was sent last, and list what never leaves this computer. It SHALL name the chosen model and whether it is on this computer.

#### Scenario: CFG-012.a Cost against the limit
- **GIVEN** a monthly limit of `10.00` and `3.12` spent this calendar month
- **WHEN** a user opens Privacy
- **THEN** it SHALL state 3.12 of 10 spent, and that at the limit autodo stops sending and says so on Today

#### Scenario: CFG-012.b The masking switch
- **GIVEN** a chosen online model `model-a`
- **WHEN** a user opens Privacy
- **THEN** it SHALL say that `model-a` runs online, show *Hide names first* as on, and say that identifiers are always hidden, whatever the switch says

#### Scenario: CFG-012.c What was sent, without the text
- **GIVEN** a cloud call of the workload `mail.summarise` that sent the fields `subject` and `body`, with 6 entities masked
- **WHEN** a user unfolds it in "What was sent last"
- **THEN** it SHALL show the time, the task in words, the fields sent and the count of masked items, and SHALL NOT show any input or output text

### Requirement: CFG-013 This installation
This installation SHALL show the instance name, the address to open it at, whether the home network can reach it, the certificate with its end date and its CA download, the running version with "Check now" while the release check is on, the health checks (HLT-012), and who can log in, each with their picture or initial (USR-011) and how many passkeys they have (USR-010). What changed is in the Logbook (CFG-049).

#### Scenario: CFG-013.a Check now
- **GIVEN** the release check is on, `0.9.2` runs, and a fake `autodo.now` lists `0.9.2` as newest
- **WHEN** a user presses "Check now"
- **THEN** one check SHALL run (REL-019), and the row SHALL show the stamp "Up to date" with the time of the check

#### Scenario: CFG-013.b No check while it is off
- **GIVEN** the release check is off
- **WHEN** a user opens This installation
- **THEN** no "Check now" SHALL be offered, the row SHALL say the check is off with a way to turn it on, and the fake `autodo.now` SHALL have received nothing

#### Scenario: CFG-013.c Health in sentences
- **GIVEN** one warning check and the others fine
- **WHEN** a user opens This installation
- **THEN** every check SHALL be listed with Fine or Needs you, its summary and its fix hint, and the warning SHALL come first

#### Scenario: CFG-013.d Who can log in
- **GIVEN** `alex` has two passkeys and `sam` none
- **WHEN** `alex` opens This installation
- **THEN** who can log in SHALL show `Alex` with 2 passkeys and a link to Your profile, and `Sam` with no passkey,
  Set a new password and Remove

### Requirement: CFG-015 The Back office API keeps secrets out
No Back office endpoint SHALL return a password, API key, session or token, recovery key or vault material, also not masked or shortened (CON-003).

#### Scenario: CFG-015.a Secrets never in an answer
- **GIVEN** a model connection saved with the key `sk-test-0123456789abcdef` and a mail connection saved with a synthetic password
- **WHEN** a user requests every Back office endpoint
- **THEN** no answer SHALL contain either secret or any part of six or more of its characters

### Requirement: CFG-017 All settings
Settings SHALL open on every setting in one table by group, also those another section changes, each row with its name, help, key and control. Search SHALL match names, help and keys. A changed row SHALL be marked "Changed" with a reset, and "Changed only (n)" SHALL filter to those. A refused value SHALL be shown next to its field. An area's paper (CFG-033) is no setting.

#### Scenario: CFG-017.a Search covers keys and help
- **WHEN** a user types `minutes` and then `newsletter` in the search
- **THEN** the first SHALL list `mail.check_minutes` by its key, the second SHALL list every setting whose name or help holds the word, and the count line SHALL say how many of all settings are shown

#### Scenario: CFG-017.b Changed only and reset
- **GIVEN** three settings that differ from their defaults
- **WHEN** a user presses "Changed only (3)" and then the reset of one row
- **THEN** the table SHALL show those three rows, then two, with the label "Changed only (2)", and the reset setting SHALL have its default again

#### Scenario: CFG-017.c Same store, every view
- **WHEN** a user changes `look.motion` in Settings and then opens Your profile and Edit as text
- **THEN** both SHALL show the new value

#### Scenario: CFG-017.d The table is the page
- **GIVEN** the areas `Household` and `Business`
- **WHEN** a user opens Settings
- **THEN** the table SHALL be shown at once with no short list and no tabs, it SHALL list `look.night_shift`,
  `region.language` and `ai.monthly_limit` among the others, and no row SHALL be for an area's paper

#### Scenario: CFG-017.e The rows line up
- **WHEN** a user opens Settings on a wide screen
- **THEN** each row's name SHALL start at the same left edge as its group's name and line, and its control
  SHALL end at the line's right edge

### Requirement: CFG-018 Edit as text
Edit as text SHALL show the text of SET-007 in an editor with line numbers, check it while the user types, colour the numbers of wrong lines in stamp red and list each with its reason and any suggestion. Save SHALL be disabled until every line is valid and something changes, and SHALL then say how many settings change.

#### Scenario: CFG-018.a A wrong line blocks Save
- **WHEN** a user changes line 12 to `mail.check_minute = 20`
- **THEN** the number 12 SHALL turn stamp red, a box SHALL say that line 12 names an unknown setting and suggest `mail.check_minutes`, and Save SHALL be disabled

#### Scenario: CFG-018.b Saving
- **WHEN** the user corrects the key and presses Save
- **THEN** before saving the page SHALL say that one setting changes, and after saving All settings SHALL show `mail.check_minutes` as `20`, marked changed

### Requirement: CFG-019 Improve this
"Improve this" on a receipt line or a shelf SHALL open All settings filtered to the settings behind that thing, with a way to show all settings again. On a card it SHALL show its corrections on the card (BRF-027).

#### Scenario: CFG-019.a From a thing to its settings
- **WHEN** a user opens All settings with the filter `mail.check_minutes,mail.noise_folder`
- **THEN** only those settings that exist SHALL be listed, the page SHALL say it is filtered, and "Show all settings" SHALL remove the filter

### Requirement: CFG-020 Setting up this computer
An unclaimed instance SHALL be set up at `/setup` (CTR-008) after a valid token, fresh or from existing data.
Fresh SHALL ask the name and language (LNG-001), the first user and the recovery sheet (VLT-006), create the
area `Household` (SCP-011) and end on First run. Existing SHALL ask cloud storage, the vault folder, name and
language, unlock (SHR-001) and end on Today. Steps SHALL go in order, and nothing SHALL be written to `/state` before the sheet is confirmed or the vault
unlocked.

#### Scenario: CFG-020.a A fresh instance
- **GIVEN** a fresh container with an empty `/state`
- **WHEN** a user enters the token from the log, chooses to start fresh, enters the name `alex-laptop` and
  English, the user `alex` with a valid password, and confirms the recovery sheet
- **THEN** the vault and the database SHALL be created with exactly one area, `Household`, `alex` SHALL be
  logged in on the hello screen of First run, and `/setup` SHALL answer `404`

#### Scenario: CFG-020.b Nothing before the recovery sheet
- **WHEN** a user stops after entering the user `alex` and the instance restarts
- **THEN** `/state` SHALL hold no vault and no database, and `/setup` SHALL start again from the token

#### Scenario: CFG-020.c Existing data
- **GIVEN** a fake Google Drive holding the vault of another instance
- **WHEN** a user sets up with existing data, connects that drive, picks the vault and unlocks it
- **THEN** the user SHALL land on Today, and First run SHALL NOT be offered

#### Scenario: CFG-020.d Steps cannot be skipped
- **WHEN** a client sends a later step before completing the earlier ones, or without the cookie of setting up
- **THEN** it SHALL be refused and nothing SHALL be stored

#### Scenario: CFG-020.e Choosing Dutch
- **GIVEN** a fresh container and a browser that prefers `en-GB`
- **WHEN** a user enters the token and the name `alex-laptop`, chooses `Nederlands`, and finishes setting up
- **THEN** the screen SHALL turn Dutch as soon as `Nederlands` is picked, every later step, the recovery sheet
  included, SHALL be given in Dutch, and `region.language` SHALL be `nl`

### Requirement: CFG-021 Logging in
The login and the recovery from the login screen SHALL follow USR-004, USR-005 and VLT-005, and SHALL return to
the screen the user asked for. The screen SHALL open on "Log in with a passkey", with a link to name and
password and back. It SHALL open on name and password, saying why, when the host name allows no passkey
(USR-010.c) or no passkey is for it, and when the browser has no passkeys.

#### Scenario: CFG-021.a Back where you were
- **GIVEN** a user without a session who opens `/money`
- **WHEN** the user logs in on the login screen
- **THEN** the browser SHALL show `/money`, and five wrong passwords in a row SHALL lock the name as USR-004 says

#### Scenario: CFG-021.b A passkey first
- **GIVEN** `alex` has a passkey on `localhost`, and no session
- **WHEN** the browser opens `/login` on `https://localhost:8443` and the user chooses "Log in with a passkey"
  and picks `alex`'s passkey
- **THEN** no name or password field SHALL have been shown, and the browser SHALL land on Today

#### Scenario: CFG-021.c Opened by an IP address
- **WHEN** the browser opens `/login` on `https://127.0.0.1:8443`
- **THEN** the screen SHALL show the name and password fields, no passkey button, and a line saying a passkey
  needs a host name

#### Scenario: CFG-021.d Opened at another address
- **GIVEN** `alex` has a passkey on `autodo-home.local` only, and `autodo.example.com` has been added to the
  host names, as when a vault is opened from a backup or on another machine
- **WHEN** the browser opens `/login` on `https://autodo.example.com`
- **THEN** the screen SHALL open on name and password with a line saying the passkeys are for another address,
  `alex`'s password SHALL log in, and the offer of CFG-031 SHALL follow in a browser not offered one before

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
- **THEN** the name and the mailbox answer SHALL be as they were, and nothing SHALL have been connected twice

### Requirement: CFG-023 What shall I call you
The first question SHALL ask for a name only: the language was chosen while setting up (CFG-020) and is changed in Regional settings (CFG-037). Once the name holds text, the question SHALL greet the user by it. Next SHALL stay faded and do nothing until the name holds text. The answer SHALL set `you.name` for this user.

#### Scenario: CFG-023.a A name is needed
- **GIVEN** an instance set up in Dutch
- **WHEN** a user presses Next with an empty name, then types `Alex` and presses Next
- **THEN** the question SHALL offer no language, the first press SHALL do nothing, and after the second `you.name` SHALL be `Alex`, `region.language` SHALL still be `nl`, and the next question SHALL be in Dutch

### Requirement: CFG-024 Which mail shall I read
The second question SHALL offer the mail presets of CON-011 and ask for the address and app password in place, with the preset's help. It SHALL test the connection (CON-010) before it counts as connected. When the server shows a certificate that is not trusted yet, the question SHALL show its fingerprint and "Trust this certificate" (CON-009); trusting it SHALL test again. "Not now" SHALL skip it.

#### Scenario: CFG-024.a Connecting a mailbox
- **GIVEN** a test IMAP server for `alex@example.com`
- **WHEN** a user picks Gmail with the host pointed at the test server, enters the address and a synthetic app password and presses Connect
- **THEN** the mail connection SHALL be tested and saved, the question SHALL show the stamp "Connected", and the API SHALL NOT return the app password

#### Scenario: CFG-024.b Not now
- **WHEN** a user presses "Not now"
- **THEN** no mail connection SHALL exist, the step SHALL show as skipped in the progress, and the next question SHALL open

#### Scenario: CFG-024.c A certificate to trust
- **GIVEN** a test IMAP server whose certificate no public authority signed, as Proton Mail Bridge's
- **WHEN** a user picks Proton Mail, enters the address and a synthetic app password and presses Connect
- **THEN** the question SHALL show the certificate's fingerprint and "Trust this certificate", nothing SHALL count as connected, and after the user trusts it the mailbox SHALL be tested again and show the stamp "Connected"

### Requirement: CFG-025 Which AI shall I use
When no model is chosen after the mail question, First run SHALL ask which AI to use, offering a runtime found on this computer (CON-013), signing in with OpenRouter (CON-017), a guided key (CON-018), and "Not now". It SHALL end with a model picked from the service's list (CON-021), a cheap, capable one picked and marked as a good start (CFG-025.d). When a model is chosen and reachable, the question SHALL NOT be shown.

#### Scenario: CFG-025.a A runtime on this computer
- **GIVEN** no AI service and a fake runtime answering on port `11434` as `host.docker.internal`, listing the model `small-local`
- **WHEN** First run reaches the question, the user picks the runtime found here and then `small-local`
- **THEN** a service with base URL `http://host.docker.internal:11434/v1` SHALL be saved, `ai.model` SHALL name `small-local`, and the question SHALL show "Connected"

#### Scenario: CFG-025.b Not asked when there is one
- **GIVEN** a chosen, reachable model
- **WHEN** a user answers the mail question
- **THEN** First run SHALL go to the backup question, and the progress SHALL show six questions

#### Scenario: CFG-025.c Signing in from first run
- **GIVEN** no AI service and a fake OpenRouter that approves the sign-in
- **WHEN** the user picks OpenRouter, signs in and picks a model
- **THEN** an `openrouter` service SHALL be saved, `ai.model` SHALL name the picked model, and the question SHALL show "Connected"

#### Scenario: CFG-025.d A good start picked
- **GIVEN** an Anthropic service listing `claude-fable-5-2`, `claude-haiku-5-5`, `claude-sonnet-5-5` and `claude-haiku-4-5`
- **WHEN** the user reaches the list of models
- **THEN** `claude-haiku-5-5`, the newest Claude Haiku, SHALL be picked and marked as a good start, and no line SHALL repeat on every model; at OpenAI the newest GPT Luna SHALL be

### Requirement: CFG-026 Where shall I keep a backup
The backup question SHALL offer the cloud storage drivers that exist and connect one by signing in at the provider (STO-006), showing what to open while it waits. "Not now" SHALL skip it, and the warning of STO-018 SHALL then stay in Connections.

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
After the last question, First run SHALL start the first mail check and show three lines one by one as it goes, from counts of what was read, filed and put away and what needs the user; then the weather word that Today would show, and "Open Today". Without a mailbox the word SHALL be Foggy, with "Connect a mailbox first" and "Open Today", so autodo can be used without one.

#### Scenario: CFG-029.a With a mailbox
- **GIVEN** a connected test mailbox with 12 synthetic mails, a fake model, and a fake triage that puts 9 away and asks about 3
- **WHEN** a user answers the last question
- **THEN** the report SHALL show the lines for 12 mails read, 9 put away and 3 that need you, in that order, then the weather word that `GET /api/today` gives, and "Open Today" SHALL open Today

#### Scenario: CFG-029.b Without a mailbox
- **GIVEN** the mail question was skipped
- **WHEN** a user answers the last question
- **THEN** the report SHALL say there is no mailbox yet, the word SHALL be Foggy, "Connect a mailbox first" SHALL go back to the mail question, and "Open Today" SHALL open Today

### Requirement: CFG-030 Where shall I keep your papers
After the backup question, First run SHALL ask where to keep a readable copy of the papers: in the drive connected for the backup, or in a folder on this computer (ARC-014), each saying that the copy is not encrypted, or "Not now". The drive SHALL be offered only when one is connected; the folder only when `/papers` is mounted, else with the launcher command.

#### Scenario: CFG-030.a In the drive
- **GIVEN** a fake Google Drive connected at the backup question
- **WHEN** the user picks the drive and confirms
- **THEN** `papers.copy_to` SHALL be `drive`, the audit log SHALL record it, and the next question SHALL open

#### Scenario: CFG-030.b No folder mounted
- **GIVEN** no folder mounted at `/papers`
- **WHEN** the user picks a folder on this computer
- **THEN** the question SHALL show the command `autodo papers` with a folder, say that it restarts autodo and that the user then logs in again and comes back here, leave `papers.copy_to` at `nowhere`, and keep asking where First run stands, so the screen follows the restart to the login on its own

#### Scenario: CFG-030.c Not now
- **GIVEN** the backup question was skipped
- **WHEN** the papers question opens and the user presses "Not now"
- **THEN** the drive SHALL be offered only as a way back to the backup question, and `papers.copy_to` SHALL stay `nowhere`

### Requirement: CFG-031 Offering a passkey
On a host name that allows passkeys (USR-010), the app SHALL offer to add one, with Not now: at the end of a
fresh setting up (CFG-020), after the recovery sheet and before First run, and once per browser after a login
with name and password, before going where the user was going.

#### Scenario: CFG-031.a Offered once
- **GIVEN** `alex` has no passkey, and the browser has never been offered one
- **WHEN** `alex` logs in with name and password on `https://localhost:8443`, chooses Not now, logs out and logs
  in with name and password again
- **THEN** the offer SHALL be shown after the first login only, and both logins SHALL end on the screen asked for

#### Scenario: CFG-031.b Not after a passkey login
- **WHEN** `alex` logs in with a passkey
- **THEN** no offer SHALL be shown

#### Scenario: CFG-031.c At the end of setting up
- **GIVEN** a fresh container opened at `https://localhost:8443`
- **WHEN** a user sets up as in CFG-020.a, and after the recovery sheet adds a passkey
- **THEN** the vault header SHALL have a passkey slot for `alex` on `localhost`, and the user SHALL land on the
  hello screen of First run; choosing Not now instead SHALL land there too, with no passkey slot

### Requirement: CFG-032 Your profile
Your profile SHALL be a page of its own at `/profile`, opened from your menu (UIX-027) and from This installation,
apart from the Back office and in its plain look: the `sheet` background, no area paper, no rail or bottom bar, and
"Back to Today". It SHALL serve the user who is logged in: their name and picture (USR-011), changing their own
password (USR-002), their passkeys with when each was added and last used, Remove, and adding one on this device
(USR-010), and Log out.

#### Scenario: CFG-032.a Your passkeys
- **GIVEN** `alex` has a passkey named `Laptop` on `localhost`, and `sam` has one passkey
- **WHEN** `alex` opens Your profile on `https://localhost:8443`
- **THEN** it SHALL list `Laptop` with its host name, when it was added and last used, and Remove, offer to add a
  passkey on this device, and show nothing of `sam`'s passkey

#### Scenario: CFG-032.b Changing your name and password
- **WHEN** `alex` changes the name to `Alexandra` and sets a new valid password twice in Your profile
- **THEN** `you.name` SHALL be `Alexandra` for `alex`, the new password SHALL log in, and the session SHALL go on

#### Scenario: CFG-032.c A page of its own
- **WHEN** `alex` opens Your profile from your menu, on a phone and on a wide screen
- **THEN** the browser SHALL be at `/profile`, the page SHALL be plain with "Back to Today" and no Back office
  sections, and "Back to Today" SHALL return to Today

### Requirement: CFG-033 Areas
The Back office SHALL have a section Areas, after Connections, listing each area with a swatch of its paper, its
charter (SCP-003), how many things it holds and "Default" on the default area, and offering "Add an area". An opened
area SHALL change its name and charter (earlier charters listed with author and time), pick a paper, pick its
`Todos from mail` (MTR-016), become the default, or be removed. A refused change SHALL say why and change nothing.

#### Scenario: CFG-033.a The list of areas
- **GIVEN** the default area `Household` with the charter `Family of four` and three facts, and the area `Business`
  with stock `sky`
- **WHEN** `alex` opens Areas
- **THEN** it SHALL list `Business` with stock `sky` and 0 things, and `Household` with stock `mint`, `Family of
  four`, 3 things and "Default", and offer "Add an area" that says the next area gets the paper `butter`

#### Scenario: CFG-033.b Adding an area and changing what it is about
- **GIVEN** the areas `Household` and `Business`
- **WHEN** `alex` adds the area `Garden` about `Allotment`, then renames it to `Allotment garden` and changes what it
  is about to `Allotment, plot 12`, and then adds an area named `household`
- **THEN** `Allotment garden` SHALL be listed with stock `butter` and `Allotment, plot 12`, its earlier version
  `Allotment` SHALL be listed with `alex` and the time it was written, the audit log SHALL record each change, and
  the area `household` SHALL be refused as a name in use

#### Scenario: CFG-033.c The default area and removing one
- **GIVEN** the default area `Household` with three facts, and the empty areas `Business` and `Garden`
- **WHEN** `alex` removes `Household`, then makes `Business` the default, removes `Business`, removes `Household`
  and removes `Garden`
- **THEN** removing `Household` SHALL first be refused because it is the default, then because it holds 3 things,
  removing `Business` SHALL be refused because it is the default, `Garden` SHALL be removed, and `Business` SHALL be
  the default area

#### Scenario: CFG-033.d Picking a paper
- **GIVEN** the area `Business` in view in the area switch
- **WHEN** `alex` opens `Business` in Areas and picks the paper `lilac`
- **THEN** the papers SHALL show a swatch each, `lilac` SHALL be marked in use, and back on Today without a reload
  the page SHALL be lilac

#### Scenario: CFG-033.e Which mail becomes a todo
- **GIVEN** the areas `Household` and `Business`, both with `Todos from mail` at its default
- **WHEN** `alex` opens `Business` in Areas and picks `Never` under `Todos from mail`
- **THEN** `Business` SHALL have `Todos from mail` at `Never` set here, and `Household` SHALL keep `Only clear requests`

### Requirement: CFG-034 A mailbox's details
`Change` on a mailbox SHALL open its details sheet: its sign-in, its server's certificate when no public authority signed it (CON-009), `Tidy this mailbox` with its settings (CON-012) and `Bring in older mail` (MIN-006), each saved on its own. A mailbox whose certificate is not trusted yet, or changed, SHALL say "Needs you" with the one action `Check the certificate`.

#### Scenario: CFG-034.a A certificate to trust
- **GIVEN** a test IMAP server with a self-signed certificate, added as the mailbox `home@example.com`
- **WHEN** a user opens Connections
- **THEN** its row SHALL say "Needs you" with the one action `Check the certificate`, which opens a sheet showing the certificate's SHA-256 fingerprint
- **AND WHEN** the user presses `Trust it`
- **THEN** the mailbox SHALL be checked again and say "Fine", and the audit log SHALL record who trusted which fingerprint

#### Scenario: CFG-034.b Tidying a mailbox
- **GIVEN** a mailbox whose server has no mailbox with the attribute `\Archive`, with the completed folder `\Archive`
- **WHEN** a user presses `Turn on` on `Tidy this mailbox` in its sheet
- **THEN** it SHALL stay Off and say that the folder for done mail was not found on the server
- **AND WHEN** the user sets the completed folder to `Done`, which exists on the server, and turns it on
- **THEN** it SHALL say On, and the audit log SHALL record it

#### Scenario: CFG-034.c Bringing in older mail
- **GIVEN** a mailbox whose `INBOX` holds 12 messages from the last 30 days and 8 older ones, none imported
- **WHEN** a user presses `Bring in older mail` in its sheet, enters 30 days and presses `Count them`
- **THEN** the sheet SHALL say 12 mails and their total size, and nothing SHALL be imported yet
- **AND WHEN** the user presses `Bring them in`
- **THEN** the backfill SHALL be confirmed for 30 days (MIN-006.b), and the sheet SHALL say the mails are being brought in

### Requirement: CFG-035 Changing what I know
Rules in What I know SHALL also list the area's learned examples (TUN-006) as learned from what you did, with Forget this and Undo and no Change. A fact or rule SHALL offer Change, which opens the side sheet with its text and its area. Save SHALL apply both together, audited (MEM-014), and the row SHALL then show the new text and area.

#### Scenario: CFG-035.a Changing a fact
- **GIVEN** the fact `The spare key is with the neighbours` in `Household`, added by `alex`
- **WHEN** `alex` opens its Change, edits the text to `The spare key is with the neighbours at number 12`, moves it to `Business` and saves
- **THEN** the fact SHALL have the new text and be in `Business`, its row SHALL say so, and the audit log SHALL record both changes

#### Scenario: CFG-035.b Learned examples among the rules
- **GIVEN** in `Household` an example of `mail.extract_actions` from `news@shop.example` with the subject `Sale ends tonight` and no todos
- **WHEN** a user opens Rules in What I know
- **THEN** it SHALL be listed as learned from what the user did, naming that sender and subject, with Forget this and no Change

### Requirement: CFG-036 Tidying people and things
A person or thing in What I know SHALL offer Change, which opens the side sheet with "Same as …" for each other one of the same kind in its area, and its area. Putting two together (SBJ-006) SHALL leave the merged one in the list, struck through with Undo. One flagged as a possible duplicate (SBJ-005) SHALL say "Maybe the same as <name>" with "Same as <name>" and "Not the same" (SBJ-011).

#### Scenario: CFG-036.a Same as, and undo
- **GIVEN** the people `Noor` and `Noor Visser` in `Household`
- **WHEN** a user opens Change on `Noor Visser`, presses "Same as Noor", and then Undo on the struck-through row
- **THEN** `Noor` SHALL first hold the facts and links of both and also be called `Noor Visser`, and after Undo both SHALL be as before

#### Scenario: CFG-036.b Moving a person or thing
- **GIVEN** the thing `Family car` in `Household` with one fact
- **WHEN** a user opens its Change and moves it to `Business`
- **THEN** `Family car` and its fact SHALL be in `Business`, and the row SHALL show `Business`

#### Scenario: CFG-036.c Maybe the same
- **GIVEN** the person `noor` flagged as a possible duplicate of `Noor`
- **WHEN** a user opens People and things
- **THEN** `noor` SHALL say "Maybe the same as Noor" with "Same as Noor" and "Not the same", and pressing "Not the same" SHALL remove both, leaving the two people apart

### Requirement: CFG-037 Regional settings
The Back office section Regional settings SHALL hold the choices that count for everyone on the instance: the
language (LNG-001) and the time format (LNG-012), each as pills that apply at once. It SHALL say that they count
for everyone who logs in, and its state line on the Back office home SHALL name the language and the time format.

#### Scenario: CFG-037.a The language for everyone
- **GIVEN** `alex` and `sam` on an English instance
- **WHEN** `alex` opens Regional settings and presses "Nederlands"
- **THEN** `region.language` SHALL be `nl`, `alex`'s page SHALL turn Dutch without a reload, and `sam`'s next
  page SHALL be Dutch too

#### Scenario: CFG-037.b The time format
- **WHEN** a user opens Regional settings and presses "12-hour"
- **THEN** `region.time_format` SHALL be `12h`, and the Back office home SHALL say English and 12-hour time

### Requirement: CFG-038 What AI may cost, in Connections
The AI group of Connections SHALL show this month's AI cost against the monthly limit (LLM-008), with `Change the
limit`, a sheet for the limit and the currency the AI services bill in.

#### Scenario: CFG-038.a Changing what AI may cost
- **GIVEN** a monthly limit of `10.00` in `EUR` and `3.12` spent this calendar month
- **WHEN** a user presses `Change the limit` in the AI group of Connections, sets the limit to `15` and saves
- **THEN** the row SHALL say 3.12 of 15.00 spent this month, `ai.monthly_limit` SHALL be `15.00`, and the audit
  log SHALL record the change
- **AND WHEN** the user empties the limit and saves
- **THEN** the row SHALL say there is no limit, and `ai.monthly_limit` SHALL be empty

### Requirement: CFG-039 Your look, in Your profile
Your profile (CFG-032) SHALL hold a Look group: night shift (UIX-006), text size and motion (UIX-030), as pills
that apply at once and count for the user who is logged in only.

#### Scenario: CFG-039.a Your look
- **GIVEN** `alex` with night shift `follow_device` and `sam` with `never`
- **WHEN** `alex` presses night shift "Always" and text size "Large" in Your profile
- **THEN** `look.night_shift` SHALL be `always` and `look.text_size` SHALL be `large` for `alex`, and `sam`'s
  look SHALL stay as it was

### Requirement: CFG-040 ID papers in What I know
The Change sheet of a person or thing in What I know (CFG-036) SHALL list, when it has any `id_document` fact, its passport, ID card and driving licence, each with the date it runs out or that it is not known, and its number as its last two characters only. Show number SHALL show the number whole, audited as a read of a sensitive fact. A person or thing without one SHALL offer Add one, which lists the three.

#### Scenario: CFG-040.a The list, masked
- **GIVEN** `Noor` with `id_document.passport.expiry` `2027-04-02` and a passport number generated for the test
- **WHEN** a user opens her Change
- **THEN** Passport SHALL say it runs out on 2 April 2027 with the number's last two characters only, and ID card and Driving licence SHALL say they are not known

#### Scenario: CFG-040.b Show number
- **GIVEN** `Noor` with a passport number
- **WHEN** `alex` presses Show number
- **THEN** the whole number SHALL show, and the audit log SHALL record that `user:alex` read it

#### Scenario: CFG-040.c A thing without ID papers
- **GIVEN** the thing `Eneco` without `id_document` facts
- **WHEN** a user opens its Change
- **THEN** it SHALL offer Add one and list no ID papers until it is pressed

### Requirement: CFG-041 Changing an ID paper
Change or Add on an ID paper (CFG-040) SHALL open a form for the date it runs out and, optionally, its number. Save SHALL store them through the action log, replacing the current values (SBJ-003), and check the deadlines at once (TSK-003).

#### Scenario: CFG-041.a Adding a passport
- **GIVEN** the person `Noor` in `Household`, today `2026-12-03` and `todo.create` at `act_with_undo`
- **WHEN** `alex` opens her Change, presses Add one, then Add on Passport, enters `2027-04-02` and a number generated for the test, and saves
- **THEN** `Noor` SHALL hold both facts, the passport row SHALL show the date and the number's last two characters, and Today SHALL have the card `Renew passport: Noor`

### Requirement: CFG-042 A warranty in What I know
The Change sheet of a person or thing in What I know (CFG-036) SHALL show, when it has a `warranty` fact, a Warranty part: the date the warranty ends, or that it ended, with `2 years by law` when it was counted, and the date it was bought with the shop and amount of the paper it came from, which opens. One without SHALL offer Add one.

#### Scenario: CFG-042.a The warranty part
- **GIVEN** the receipt of WRT-002.a filed
- **WHEN** a user opens the Change of `Bosch dishwasher`
- **THEN** it SHALL say under warranty until 2 November 2028, 2 years by law, and bought on 2 November 2026 at `Coolblue` for € 649,00, with the receipt to open

#### Scenario: CFG-042.b A thing without a warranty
- **GIVEN** the thing `Eneco` without `warranty` facts
- **WHEN** a user opens its Change
- **THEN** it SHALL offer Add one for a warranty

### Requirement: CFG-043 Changing a warranty
Change or Add on a warranty (CFG-042) SHALL open a form for the date it was bought and the date the warranty ends. An empty end date SHALL mean two years after the date it was bought. Save SHALL store both through the action log as `warranty.track` by that user, replacing the current values (SBJ-003).

#### Scenario: CFG-043.a A longer warranty from the maker
- **GIVEN** `Bosch dishwasher` with `warranty.until` `2028-11-02`, counted by law
- **WHEN** `alex` opens its Change, presses Change on the warranty, enters `2031-11-02` and saves
- **THEN** `Bosch dishwasher` SHALL hold `warranty.until` `2031-11-02`, the part SHALL no longer say `2 years by law`, and the action log SHALL record it by `user:alex`

#### Scenario: CFG-043.b Empty means by law
- **GIVEN** the thing `Gazelle bike` without `warranty` facts
- **WHEN** `alex` presses Add one, enters bought on `2026-05-31`, leaves the end date empty and saves
- **THEN** it SHALL hold `warranty.bought_on` `2026-05-31` and `warranty.until` `2028-05-31`

### Requirement: CFG-044 The summary in What I know
When an area has a current summary (MEM-015, SCP-018), Facts in What I know SHALL start with it: its text, that it is used when everything doesn't fit, and how many facts and rules it was made from. "What it's made from" SHALL open a side sheet listing those facts and rules. The summary SHALL offer no Change and no Forget this. With All areas chosen, each area's summary SHALL be listed, naming its area.

#### Scenario: CFG-044.a The summary and its sources
- **GIVEN** `Household` with a current summary made from 42 facts and 7 rules
- **WHEN** a user opens Facts in What I know in `Household`, and presses "What it's made from"
- **THEN** the list SHALL start with the summary, saying it was made from 42 facts and 7 rules, and the side sheet SHALL list those 49 items

#### Scenario: CFG-044.b No current summary, no row
- **GIVEN** `Household` whose summary was made from a fact that has since been forgotten
- **WHEN** a user opens Facts in What I know in `Household`
- **THEN** no summary SHALL be listed

### Requirement: CFG-045 A fault of autodo is not a wrong login
When the instance fails to answer a login on the login screen (CFG-021), with a server error or no answer at all,
the screen SHALL say that autodo could not check the login and that it is not the user's mistake. It SHALL NOT
say that the name, password or passkey was wrong.

#### Scenario: CFG-045.a A server error on a password or passkey login
- **WHEN** a password login or a passkey login gets a server error, or no answer, from the instance
- **THEN** the screen SHALL say autodo could not check the login and that it is not the user's mistake, SHALL NOT
  say the name, password or passkey did not match, and SHALL keep the typed password

### Requirement: CFG-046 Recording AI calls from Privacy
Privacy SHALL offer to record AI calls (LLM-023). Before it starts, it SHALL say what is kept, for how long, that it is in memory only, and who can look. While it is on, Privacy SHALL say who turned it on and when it stops, offer to stop and delete, and list the recorded calls, newest first, each with its task, time, how sure the model was, and a mark when its answer was not usable. It SHALL show the newest 10 with a way to the rest.

#### Scenario: CFG-046.a Turning it on asks first
- **WHEN** a user presses "Record for a day" in Privacy
- **THEN** a side sheet SHALL say what is kept and who can look, and recording SHALL start only when the user confirms there

#### Scenario: CFG-046.b While it is on
- **GIVEN** `alex` turned the recorder on, and 2 calls were made, of which one answer was not valid
- **WHEN** `sam` opens Privacy
- **THEN** it SHALL say that Alex turned it on and when it stops, list both calls with the newest first, and mark the one that was not usable

#### Scenario: CFG-046.c Stop and delete
- **GIVEN** the recorder on, with recorded calls
- **WHEN** a user presses "Stop and delete"
- **THEN** Privacy SHALL say that recording is off, and SHALL list no recorded calls

### Requirement: CFG-047 Look inside a call
A recorded call SHALL open in a side sheet that shows what was sent, what came back and what was hidden (LLM-024). Placeholders SHALL be marked in the text, and pressing one SHALL show its original value in its place, and the placeholder again when pressed once more. The instructions SHALL be folded until asked for. A call of a model on this computer SHALL offer to try the name hiding (RED-012). A call made for a chat SHALL be listed and opened only for the user whose chat it is.

#### Scenario: CFG-047.a A placeholder and its value
- **GIVEN** a recorded call in which `Jan Jansen` was sent as `[NAME_1]`
- **WHEN** a user opens it and presses `[NAME_1]` in the text
- **THEN** `Jan Jansen` SHALL stand in its place, and "What was hidden" SHALL list `Jan Jansen`, sent as `[NAME_1]`, by the name finder

#### Scenario: CFG-047.b An answer that was not usable
- **GIVEN** a recorded call whose answer was cut off at the output limit
- **WHEN** a user opens it
- **THEN** it SHALL show the answer as it came back, and say that it was cut off

#### Scenario: CFG-047.c Trying the name hiding
- **GIVEN** a recorded call of a model on this computer whose text names `Jan Jansen`
- **WHEN** a user presses "Try the name hiding" and then "Show what was really sent"
- **THEN** the text SHALL first show `[NAME_1]`, with a line that nothing was sent, and then `Jan Jansen` again

#### Scenario: CFG-047.d Someone else's chat
- **GIVEN** the recorder on, and a question that `sam` asked in Find
- **WHEN** `alex` opens Privacy, and asks the API for that recorded call
- **THEN** the call SHALL NOT be listed or counted, and the API SHALL answer that it does not exist

### Requirement: CFG-048 How the model does
Privacy SHALL show, for the chosen model over the last 30 days and per task, how many answers it gave, how many were not usable, how many it was unsure about, the median duration, and the cost for a model that is not on this computer. It SHALL use only the measurements every call leaves (MSC-010), whether or not the recorder is on.

#### Scenario: CFG-048.a Per task
- **GIVEN** the chosen online model answered `mail.triage` 10 times in the last 30 days, of which 1 was not valid and 2 were marked `low confidence`, and once more 31 days ago
- **WHEN** a user opens Privacy
- **THEN** sorting mail SHALL show 10 answers, 1 not usable and 2 unsure, with the median duration and the cost of those 10

#### Scenario: CFG-048.b Only the chosen model
- **GIVEN** another model that answered in the last 30 days, before the user chose the current one
- **WHEN** a user opens Privacy
- **THEN** the numbers SHALL be those of the current model only

### Requirement: CFG-049 Logbook
The Logbook section SHALL show the logbook (USR-015) by day, newest first, each line with its time and its kind, with a filter for the kind (All, Settings, Connections, Logins, Backups, and Mail, papers, todos), Show older while there are older days, and a link to Put away for what autodo did. A filter with nothing to show SHALL say so.

#### Scenario: CFG-049.a Filtering by kind
- **GIVEN** `alex` logged in, turned on access from the home network and marked a todo done
- **WHEN** a user opens the Logbook and picks Logins
- **THEN** only the login SHALL be shown, and picking All SHALL show the three lines newest first

#### Scenario: CFG-049.b Older days
- **GIVEN** more logbook lines than one answer holds
- **WHEN** a user presses Show older until it is gone
- **THEN** every line SHALL have been shown once, down to the first day

#### Scenario: CFG-049.c To what autodo did
- **WHEN** a user presses Open Put away in the Logbook
- **THEN** the receipt SHALL open
