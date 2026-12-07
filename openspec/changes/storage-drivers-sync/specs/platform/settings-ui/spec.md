## MODIFIED Requirements

### Requirement: CFG-001 Setup wizard steps
After a valid setup token (CTR-008), `/setup` SHALL lead through five steps in order: the machine name, the first user, the recovery sheet (VLT-006), cloud storage (STO-005, STO-006), and done. Going back SHALL keep what was entered, except passwords. Nothing SHALL be written to `/state` or the storage backend until the recovery sheet is confirmed.

#### Scenario: CFG-001.a A fresh instance is set up in the browser
- **GIVEN** a fresh container with an empty `/state`
- **WHEN** a user enters the token from the log, the name `alex-laptop`, the user `alex` with a valid password, confirms the recovery sheet, and connects a fake Google Drive on the cloud storage step
- **THEN** the vault, the database and the storage folder SHALL be created, the first `sync` run SHALL start, `alex` SHALL be logged in on the home page, `/setup` SHALL answer `404`, and no file SHALL have been edited by hand

#### Scenario: CFG-001.b Abandoned wizard writes nothing
- **WHEN** a user stops after the first-user step, and the instance restarts
- **THEN** `/state` SHALL hold no vault, database or storage folder, a new token SHALL be printed, and the wizard SHALL start from the token step

#### Scenario: CFG-001.c Steps cannot be skipped
- **WHEN** a client posts to a later step before completing the earlier ones, or without the wizard's cookie
- **THEN** it SHALL be sent back to the first incomplete step and nothing SHALL be stored

### Requirement: CFG-002 Setup or restore
The first wizard step after the token SHALL offer a choice between setting up a new instance and restoring from cloud storage (STO-013).

#### Scenario: CFG-002.a Choice is offered
- **WHEN** a client submits a valid setup token
- **THEN** the next page SHALL offer `Set up a new instance` and `Restore from cloud storage`, and each SHALL lead to its own steps

### Requirement: CFG-005 Settings home
The Settings page SHALL list every Settings page under its group, each with one line on its current state from data the instance already keeps (appearance, who can log in, AI models and mailboxes with their reachability, the cloud storage driver and its last successful sync, whether the home network is open, the system status in a word and an icon). It SHALL say that what the assistant may do and what was sent to AI services are on the Assistant page.

#### Scenario: CFG-005.a State at a glance
- **GIVEN** users `alex` and `sam`, the model connection `laptop-ollama` not tested yet, the mailbox `home-mail` reachable, no cloud storage and LAN access off
- **WHEN** `alex` opens Settings
- **THEN** the page SHALL name `alex` and `sam`, `laptop-ollama` as not tested yet, `home-mail` as reachable, that no cloud storage is connected, and that only this computer can open autodo, and SHALL link to the Assistant page

## ADDED Requirements

### Requirement: CFG-006 Cloud storage page
The `Cloud storage` page SHALL show where the data is kept (STO-004), the connected driver with its account, the last successful sync and drill, and the warnings of STO-005 and STO-012. A logged-in user SHALL be able to connect a driver, start a sync or a drill, and disconnect. Each change SHALL be recorded in the audit log.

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

## REMOVED Requirements

### Requirement: CFG-004 Backup settings page
**Reason**: There is no backup target any more; cloud storage replaces it (STO-005, STO-006) and its page is CFG-006.

**Migration**: None. `/settings/backups` redirects to the `Cloud storage` page (CFG-006.c).
