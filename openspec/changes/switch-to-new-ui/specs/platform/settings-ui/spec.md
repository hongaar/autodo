## RENAMED Requirements
- FROM: `### Requirement: CFG-020 Setting up this computer in the new look`
- TO: `### Requirement: CFG-020 Setting up this computer`
- FROM: `### Requirement: CFG-021 Logging in, in the new look`
- TO: `### Requirement: CFG-021 Logging in`

## MODIFIED Requirements

### Requirement: CFG-026 Where shall I keep a backup
The backup question SHALL offer the cloud storage drivers that exist and connect one by signing in at the provider (STO-006), showing what to open while it waits. "Not now" SHALL skip it, and the warning of STO-018 SHALL then stay in Connections.

#### Scenario: CFG-026.a Google Drive
- **GIVEN** a fake Google sign-in service and Drive API
- **WHEN** a user picks Google Drive and the fake service approves the code shown
- **THEN** the question SHALL say Google Drive of the account's address is connected, with the stamp "Connected", and a `sync` run SHALL start

#### Scenario: CFG-026.b Not now
- **WHEN** a user presses "Not now"
- **THEN** no cloud storage SHALL be connected, and Today SHALL show that losing this computer loses the data

### Requirement: CFG-013 This computer
This computer SHALL show the instance name, the address to open it at, whether the home network can reach it, the certificate with its end date and its CA download, the running version with "Check now" while the release check is on, the health checks (HLT-012), who can log in, and the audit log (USR-009).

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

### Requirement: CFG-007 The Back office home
The Back office (`/office`, opened from your menu, UIX-027) SHALL use the plain `sheet` background with no area paper and no rail, and offer "Back to Today". It SHALL list seven sections in this order: What I did, What I may do, What I know, Connections, Privacy, This computer, Settings, each with one state line that the API works out from data the instance already keeps.

#### Scenario: CFG-007.a State at a glance
- **GIVEN** an instance with 38 actions applied since yesterday and none undone, the mailbox `alex@example.com` reachable and `studio@example.com` needing a new sign-in, and 3 settings that differ from their defaults
- **WHEN** `alex` opens the Back office from the avatar menu
- **THEN** the seven sections SHALL be listed in order, What I did SHALL say 38 things since yesterday and nothing put back, Connections SHALL say that one mailbox needs you, and Settings SHALL say that 3 settings differ from how they came

#### Scenario: CFG-007.b Plain and apart from the daily app
- **GIVEN** the area `Household` chosen in the area switch
- **WHEN** a user opens the Back office on a phone and on a wide screen
- **THEN** the page SHALL have the `sheet` background and no area paper, the bottom bar and the rail SHALL NOT be shown, the sections SHALL be a list on the phone and a menu on the left on the wide screen, and "Back to Today" SHALL return to Today with `Household` still chosen

### Requirement: CFG-011 Connections
Connections SHALL list mailboxes, bank accounts, AI models, and papers and backups. Each row SHALL have a state word (Fine or Needs you) and at most one action of its own. Adding a mailbox or an AI model SHALL open from a button.

#### Scenario: CFG-011.a A mailbox that needs you
- **GIVEN** the mail connection `studio@example.com` whose last sign-in was refused
- **WHEN** a user opens Connections
- **THEN** its row SHALL say "Needs you" with the one action "Sign in again", and the other mailbox SHALL say "Fine" with no action

#### Scenario: CFG-011.b Adding from a button
- **WHEN** a user presses "Add a mailbox" and then "Add an AI model"
- **THEN** each SHALL open the form for it in a sheet, with the presets of CON-011, which find a service on this computer (CON-013), and no form SHALL be shown before its button is pressed

#### Scenario: CFG-011.c Papers and backups
- **GIVEN** cloud storage on a fake Google Drive, last synced today at 03:00
- **WHEN** a user opens Connections
- **THEN** papers and backups SHALL say that the data is kept on this computer with an encrypted copy in Google Drive, last made at 03:00, with `Make one now`

#### Scenario: CFG-011.d The bank
- **GIVEN** a ledger account `Fakebank, current account` whose last statement file is from 8 December
- **WHEN** a user opens Connections
- **THEN** the bank row SHALL name it, say that statements come in as files and that autodo can only look, and give the date of the last statement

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
- **THEN** every step after that SHALL be in Dutch, the recovery sheet SHALL be in Dutch, and `you.language`
  SHALL be `nl`

### Requirement: CFG-021 Logging in
The login and the recovery from the login screen SHALL follow USR-004, USR-005 and VLT-005, and SHALL return to
the screen the user asked for.

#### Scenario: CFG-021.a Back where you were
- **GIVEN** a user without a session who opens `/money`
- **WHEN** the user logs in on the login screen
- **THEN** the browser SHALL show `/money`, and five wrong passwords in a row SHALL lock the name as USR-004 says

## REMOVED Requirements

### Requirement: CFG-001 Setup wizard steps
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Setting up this computer (CFG-020) holds the steps and their rules.

### Requirement: CFG-003 Instance settings page
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: The computer's name, language, LAN access and host names are settings (SET-011), changed in Settings (CFG-016 to CFG-018); This computer shows them (CFG-013).

### Requirement: CFG-005 Settings home
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: The Back office home (CFG-007).

### Requirement: CFG-006 Cloud storage page
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Papers and backups in Connections (CFG-011). Sharing one vault between computers (the lease, a handover, forks, replacing this computer's data) has no screen yet; that is a Backlog issue.

### Requirement: CFG-014 Nothing is lost
**Reason**: It checked the move from the old pages to the Back office, which this change completes.

**Migration**: None: the Back office sections (CFG-007 to CFG-013) are the administrative screens.

