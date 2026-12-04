# platform/settings-ui Specification

## Purpose

Makes every setting and administrative action of an instance available in the web UI, from claiming a fresh container with the setup wizard to the settings pages used afterwards, so nobody has to edit a file or run a command beyond starting the container (constitution P14).

## Requirements

### Requirement: CFG-001 Setup wizard steps
After a valid setup token (CTR-008), `/setup` SHALL lead through four steps in order: the machine name and storage backend, the first user, the recovery sheet (VLT-006), and done. Going back SHALL keep what was entered, except passwords. Nothing SHALL be written to `/state` or the storage backend until the recovery sheet is confirmed.

#### Scenario: CFG-001.a A fresh instance is set up in the browser
- **GIVEN** a fresh container with an empty `/state`
- **WHEN** a user enters the token from the log, the name `alex-laptop`, the default backend, the user `alex` with a valid password, and confirms the recovery sheet
- **THEN** the vault, the database and the storage folder SHALL be created, `alex` SHALL be logged in on the home page, `/setup` SHALL answer `404`, and no file SHALL have been edited by hand

#### Scenario: CFG-001.b Abandoned wizard writes nothing
- **WHEN** a user stops after the first-user step, and the instance restarts
- **THEN** `/state` SHALL hold no vault, database or storage folder, a new token SHALL be printed, and the wizard SHALL start from the token step

#### Scenario: CFG-001.c Steps cannot be skipped
- **WHEN** a client posts to a later step before completing the earlier ones, or without the wizard's cookie
- **THEN** it SHALL be sent back to the first incomplete step and nothing SHALL be stored

### Requirement: CFG-002 Setup or restore
The first wizard step after the token SHALL offer a choice between setting up a new instance and restoring from a backup (BAK-009).

#### Scenario: CFG-002.a Choice is offered
- **WHEN** a client submits a valid setup token
- **THEN** the next page SHALL offer `Set up a new instance` and `Restore from a backup`, and each SHALL lead to its own steps

### Requirement: CFG-003 Instance settings page
A logged-in user SHALL be able to change, on the `Name and home network` page under Settings › This computer, the instance name (USR-008), LAN access (CTR-005) and the extra certificate host names (CTR-004). Each change SHALL be validated, stored in `/state` and recorded in the audit log. LAN access SHALL take effect for the next request. A host name change SHALL say that it takes effect after a restart.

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

### Requirement: CFG-004 Backup settings page
A logged-in user SHALL be able to set the backup target folder on the settings page. The folder SHALL be an absolute path that the app user can write, outside any git worktree, and outside both `/state` and the storage backend folder. Saving a new target SHALL create the backup repository there if there is none (BAK-001).

#### Scenario: CFG-004.a Setting the target
- **WHEN** a user sets the target to a writable mounted folder such as `/backup`
- **THEN** a repository SHALL be created there, the page SHALL show the target with `no backup yet`, and the audit log SHALL record the change

#### Scenario: CFG-004.b Unsafe targets are refused
- **WHEN** a user enters a relative path, a folder inside `/state` or the storage backend folder, a folder inside a git worktree, or one the app user cannot write
- **THEN** the page SHALL name the reason and nothing SHALL change

### Requirement: CFG-005 Settings home
The Settings page SHALL list every Settings page under its group, each with one line on its current state from data the instance already keeps (appearance, who can log in, AI models and mailboxes with their reachability, the last successful backup, whether the home network is open, the system status in a word and an icon). It SHALL say that what the assistant may do and what was sent to AI services are on the Assistant page.

#### Scenario: CFG-005.a State at a glance
- **GIVEN** users `alex` and `sam`, the model connection `laptop-ollama` not tested yet, the mailbox `home-mail` reachable, no backup yet and LAN access off
- **WHEN** `alex` opens Settings
- **THEN** the page SHALL name `alex` and `sam`, `laptop-ollama` as not tested yet, `home-mail` as reachable, that there is no backup yet, and that only this computer can open autodo, and SHALL link to the Assistant page
