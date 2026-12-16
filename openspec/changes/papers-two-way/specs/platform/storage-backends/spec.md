## MODIFIED Requirements

### Requirement: STO-017 The papers ability
A cloud driver MAY have the ability `papers`. Such a driver SHALL list (STO-025), read, write, replace and remove plain files only under its papers folder, which it creates when the copy is turned on, and SHALL refuse any path outside it before contacting the provider. The papers folder is a path from the top of the service, `autodo papers` until a user saves another (STO-022). `google_drive` and `proton_drive` SHALL have the ability.

#### Scenario: STO-017.a The ability is in the contract suite
- **WHEN** the storage contract suite runs
- **THEN** every driver that says it has `papers` SHALL pass writing a nested file, listing it with its size, reading it back, replacing it, removing it, and refusing `../vault.json` and an absolute path before any provider call, and a driver that gives ids SHALL list a moved file with the id it had

#### Scenario: STO-017.b Only the papers folder is plain
- **GIVEN** a fake Google Drive, a copy turned on and a `sync` run done
- **WHEN** every file outside `autodo papers` is read as bytes
- **THEN** STO-007.b SHALL still hold for them, and the files under `autodo papers` SHALL be the documents' original bytes

#### Scenario: STO-017.c Another folder name
- **GIVEN** papers kept in a fake Google Drive, in `autodo papers`
- **WHEN** a user saves the path `Family/Papers` on the papers row's `Change the folder` sheet and the copy is updated
- **THEN** the same folder SHALL have been moved into a folder `Family` and renamed `Papers`, the documents SHALL be in it and not written again, Google Drive SHALL have received no delete, and the audit log SHALL record `autodo papers` and `Family/Papers`

### Requirement: STO-021 Where papers are kept, in Connections
The Papers and backups group (CFG-011) SHALL always show where papers are kept: in a named service and folder, on this computer, or only in autodo, with the Inbox folder if any, and that changes there come back (on Google Drive, except new files). `Change` SHALL offer each connected service with `papers`, `In a folder on your computer` and `Not outside the autodo app`. Choosing this computer while no folder is mounted SHALL show the command `autodo papers` (LCH-022) and change nothing.

#### Scenario: STO-021.a Choosing a service
- **GIVEN** a fake Proton Drive connected and papers kept only in autodo
- **WHEN** a user opens Connections, presses `Change` on the papers row, and chooses Proton Drive in the sheet, which says that the files there are not locked
- **THEN** the row SHALL first say that papers are not available outside the autodo app, and then that they are also kept in Proton Drive in `autodo papers`, with an Inbox folder

#### Scenario: STO-021.b No folder on this computer yet
- **GIVEN** no folder mounted at `/papers`
- **WHEN** a user chooses `In a folder on your computer`
- **THEN** the sheet SHALL show the command `autodo papers` with a folder, and `papers.copy_to` SHALL stay as it was

#### Scenario: STO-021.c The row says changes come back
- **GIVEN** papers kept in a fake Google Drive, then in a fake Proton Drive
- **WHEN** a user opens Connections each time
- **THEN** the papers row SHALL first say that changes there come back except new files, and then that changes there come back

## ADDED Requirements

### Requirement: STO-025 Listing the papers folder
A driver with the `papers` ability SHALL list every file under its papers folder at any depth with its path, size, change time and, where the service gives one, an id that stays the same when the file is moved or renamed. `google_drive` SHALL list only the files autodo made, which is all its `drive.file` scope can see.

#### Scenario: STO-025.a Google Drive lists only its own files
- **GIVEN** papers kept in a fake Google Drive, and a file in the papers folder that another app made
- **WHEN** the `paper-copy` job runs
- **THEN** that file SHALL not be listed or taken in

