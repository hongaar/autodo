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
The `Cloud storage` page SHALL show where the data is kept (STO-004), the driver and account, the last sync and drill, the lease with every sharing instance and its heartbeat, any branches (SHR-008), and the warnings of STO-005 and STO-012. A logged-in user SHALL be able to connect, sync, drill, disconnect, release, request or take over the lease, resolve a fork, and replace this computer's data (SHR-011). Each change SHALL be audited.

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
