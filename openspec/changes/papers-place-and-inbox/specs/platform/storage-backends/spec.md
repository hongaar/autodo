## MODIFIED Requirements

### Requirement: STO-016 The inbox ability
A cloud driver MAY have the optional ability `inbox`. Such a driver SHALL keep a folder `Inbox` inside its papers folder (STO-017), created while the papers are kept there, list every file in it at any depth with path, size and modification time, read a file by path (including names the object store refuses, STO-001), and move a file within it. It SHALL offer no other way to write, rename or delete there. `proton_drive` SHALL have the ability; `google_drive` (STO-015) and `local_dir` SHALL NOT.

#### Scenario: STO-016.a The ability is in the contract suite
- **WHEN** the storage contract suite runs
- **THEN** every driver that says it has `inbox` SHALL pass listing nested files, reading one, moving one into a new subfolder and back, and refusing a path outside the inbox folder before contacting the provider, and the object operations of STO-001 SHALL refuse any name under `inbox/`

#### Scenario: STO-016.b Names the object store would refuse
- **GIVEN** a fake Proton Drive CLI whose inbox folder holds `Scan 12 March.PDF` and `bank/Statement Q1.xml`
- **WHEN** the driver lists the inbox folder, reads both files and moves `bank/Statement Q1.xml` to `archive/bank/Statement Q1.xml`
- **THEN** it SHALL return both paths as they are named, with their sizes, and their exact bytes, the CLI SHALL have been asked for that one move and no delete, and every path it was asked for SHALL be under `/autodo/autodo papers/Inbox`

### Requirement: STO-017 The papers ability
A cloud driver MAY have the ability `papers`. Such a driver SHALL write, replace and remove plain files only under its papers folder, next to its vault folder, which it creates when the copy is turned on, and SHALL refuse any path outside it before contacting the provider. The folder is named `autodo papers` until a user saves another name on the service's `Change` sheet, which is audited; nothing in the old folder is deleted. `google_drive` and `proton_drive` SHALL have the ability.

#### Scenario: STO-017.a The ability is in the contract suite
- **WHEN** the storage contract suite runs
- **THEN** every driver that says it has `papers` SHALL pass writing a nested file, replacing it, removing it, and refusing `../vault.json` and an absolute path before any provider call

#### Scenario: STO-017.b Only the papers folder is plain
- **GIVEN** a fake Google Drive, a copy turned on and a `sync` run done
- **WHEN** every file outside `autodo papers` is read as bytes
- **THEN** STO-007.b SHALL still hold for them, and the files under `autodo papers` SHALL be the documents' original bytes

#### Scenario: STO-017.c Another folder name
- **GIVEN** papers kept in a fake Google Drive, in `autodo papers`
- **WHEN** a user saves the folder name `Family papers` on Google Drive's `Change` sheet and the copy is updated
- **THEN** the documents SHALL be in a folder `Family papers`, Google Drive SHALL have received no delete, and the audit log SHALL record the new name

## ADDED Requirements

### Requirement: STO-021 Where papers are kept, in Connections
The Papers and backups group (CFG-011) SHALL always show where papers are kept: in a named service and folder, in a folder on this computer, or only in autodo, saying where the Inbox folder is when there is one. Its `Change` SHALL offer every connected service with the `papers` ability, `In a folder on your computer` and `Not outside the autodo app`. Choosing the folder on this computer while none is mounted SHALL show the launcher command `autodo papers` (LCH-022) and change nothing.

#### Scenario: STO-021.a Choosing a service
- **GIVEN** a fake Proton Drive connected and papers kept only in autodo
- **WHEN** a user opens Connections, presses `Change` on the papers row, chooses Proton Drive and confirms that the copy is not encrypted
- **THEN** the row SHALL first say that papers are kept only in autodo, and then that they are kept in Proton Drive in `autodo papers`, with the Inbox folder there

#### Scenario: STO-021.b No folder on this computer yet
- **GIVEN** no folder mounted at `/papers`
- **WHEN** a user chooses `In a folder on your computer`
- **THEN** the sheet SHALL show the command `autodo papers` with a folder, and `papers.copy_to` SHALL stay as it was
