## ADDED Requirements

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
