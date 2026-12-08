## MODIFIED Requirements

### Requirement: CFG-001 Setup wizard steps
After a valid setup token (CTR-008), `/setup` SHALL lead through six steps in order: the machine name and the language (LNG-001), the first user, the recovery sheet (VLT-006), cloud storage (STO-005, STO-006), updates (REL-017), and done. Going back SHALL keep what was entered, except passwords. Nothing SHALL be written to `/state` or the storage backend until the recovery sheet is confirmed.

#### Scenario: CFG-001.a A fresh instance is set up in the browser
- **GIVEN** a fresh container with an empty `/state`
- **WHEN** a user enters the token from the log, the name `alex-laptop`, the user `alex` with a valid password, confirms the recovery sheet, connects a fake Google Drive on the cloud storage step, and keeps the release check on at the updates step
- **THEN** the vault, the database and the storage folder SHALL be created, the first `sync` run SHALL start, the release check SHALL be on, `alex` SHALL be logged in on the home page, `/setup` SHALL answer `404`, and no file SHALL have been edited by hand

#### Scenario: CFG-001.b Abandoned wizard writes nothing
- **WHEN** a user stops after the first-user step, and the instance restarts
- **THEN** `/state` SHALL hold no vault, database or storage folder, a new token SHALL be printed, and the wizard SHALL start from the token step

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
