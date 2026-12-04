# platform/storage-backends Specification

## Purpose

Gives autodo one small object-store interface for everything it keeps outside the instance's working database, with interchangeable drivers that all pass the same contract suite, starting with a local folder that makes the instance the permanent holder of its own write lease (ADR 0007).

## Requirements

### Requirement: STO-001 Storage backend contract
Every storage backend driver SHALL support getting, putting, listing by prefix, deleting and inspecting whole objects by name, and SHALL say which optional abilities it has. A put SHALL be atomic: a reader SHALL see either the old object or the whole new one. Object names SHALL be relative paths of lowercase letters, digits, `-`, `_`, `.` and `/`, with no empty, `.` or `..` part.

#### Scenario: STO-001.a Registered drivers pass the suite
- **WHEN** the storage contract suite runs
- **THEN** it SHALL run against every registered driver, and each SHALL pass put, get, overwrite, list by prefix, stat, delete, missing-object and invalid-name checks

#### Scenario: STO-001.b Puts are atomic
- **WHEN** an object is overwritten while another reader reads it repeatedly
- **THEN** every read SHALL return either the complete old content or the complete new content

#### Scenario: STO-001.c Unsafe names are refused
- **WHEN** a caller uses the name `../x`, `/abs`, `a//b`, `a/./b`, `UPPER` or an empty name
- **THEN** the operation SHALL be refused before the backend is touched

#### Scenario: STO-001.d The suite catches a broken driver
- **WHEN** the contract suite runs against a test driver whose put leaves a partly written object visible
- **THEN** the suite SHALL fail for that driver

### Requirement: STO-002 `local_dir` driver
The `local_dir` driver SHALL keep objects as files under one folder: `/state/storage` by default, or another absolute path the user chooses. It SHALL write each object to a temporary file in the same folder and rename it into place, SHALL create files and folders readable by the owner only, and SHALL refuse a folder that lies inside a git worktree or cannot be written.

#### Scenario: STO-002.a Default folder
- **WHEN** the setup wizard finishes with the default backend
- **THEN** the backend SHALL be `local_dir` at `/state/storage`, and its files and folders SHALL be accessible by the owner only

#### Scenario: STO-002.b Chosen folder is checked
- **WHEN** the user chooses a folder that is a relative path, lies inside a git worktree, or cannot be written by the app user
- **THEN** the wizard SHALL refuse it, name the reason, and write nothing

#### Scenario: STO-002.c No temporary files are left behind
- **WHEN** a put is interrupted after its temporary file was written
- **THEN** the object SHALL keep its previous content, and the leftover temporary file SHALL be removed the next time the backend is opened

### Requirement: STO-003 Permanent lease holder on a local backend
An instance on a `local_dir` backend SHALL be the permanent holder of its own write lease: it SHALL never wait for or hand over the lease, and the health and settings pages SHALL say `this instance holds the write lease (single instance)`.

#### Scenario: STO-003.a Lease is always held
- **GIVEN** an instance on the `local_dir` backend
- **WHEN** a job is due, or a user opens the settings page
- **THEN** the job SHALL start without any lease check that could refuse it, and the page SHALL show the single-instance lease text

### Requirement: STO-004 Backend location is kept outside the vault
The chosen backend and its settings SHALL be stored in `/state`, so that the instance can find the vault header before anyone has logged in. The settings page SHALL show the backend and its folder read-only.

#### Scenario: STO-004.a Locked instance finds its vault
- **GIVEN** an instance set up with `local_dir` at a chosen folder
- **WHEN** it restarts and a user logs in
- **THEN** it SHALL read the vault header from that folder and unlock

#### Scenario: STO-004.b Backend is shown read-only
- **WHEN** a logged-in user opens the settings page
- **THEN** it SHALL show the driver `local_dir` and its folder, with no control to change them
