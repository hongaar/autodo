## MODIFIED Requirements

### Requirement: CFG-001 Setup wizard steps
After a valid setup token (CTR-008), `/setup` SHALL lead through six steps in order: the machine name, the first user, the recovery sheet (VLT-006), cloud storage (STO-005, STO-006), updates (REL-017), and done. Going back SHALL keep what was entered, except passwords. Nothing SHALL be written to `/state` or the storage backend until the recovery sheet is confirmed.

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
