## MODIFIED Requirements

### Requirement: STO-016 The inbox ability
A cloud driver MAY have the optional ability `inbox`. Such a driver SHALL keep a folder `Inbox` inside its papers folder (STO-017), created while the papers are kept there, list every file in it at any depth with path, size and modification time, read a file by path (including names the object store refuses, STO-001), and move a file within it. It SHALL offer no other way to write, rename or delete there. `proton_drive` SHALL have the ability; `google_drive` (STO-015) and `local_dir` SHALL NOT.

#### Scenario: STO-016.a The ability is in the contract suite
- **WHEN** the storage contract suite runs
- **THEN** every driver that says it has `inbox` SHALL pass listing nested files, reading one, moving one into a new subfolder and back, and refusing a path outside the inbox folder before contacting the provider, and the object operations of STO-001 SHALL refuse any name under `inbox/`

#### Scenario: STO-016.b Names the object store would refuse
- **GIVEN** a fake Proton Drive CLI whose inbox folder holds `Scan 12 March.PDF` and `bank/Statement Q1.xml`
- **WHEN** the driver lists the inbox folder, reads both files and moves `bank/Statement Q1.xml` to `archive/bank/Statement Q1.xml`
- **THEN** it SHALL return both paths as they are named, with their sizes, and their exact bytes, the CLI SHALL have been asked for that one move and no delete, and every file it read or moved SHALL be under `/autodo papers/Inbox`

### Requirement: STO-017 The papers ability
A cloud driver MAY have the ability `papers`. Such a driver SHALL write, replace and remove plain files only under its papers folder, which it creates when the copy is turned on, and SHALL refuse any path outside it before contacting the provider. The papers folder is a path from the top of the service of one to five folder names separated by `/`, `autodo papers` until a user saves another path on the service's `Change` sheet (STO-022). `google_drive` and `proton_drive` SHALL have the ability.

#### Scenario: STO-017.a The ability is in the contract suite
- **WHEN** the storage contract suite runs
- **THEN** every driver that says it has `papers` SHALL pass writing a nested file, replacing it, removing it, and refusing `../vault.json` and an absolute path before any provider call

#### Scenario: STO-017.b Only the papers folder is plain
- **GIVEN** a fake Google Drive, a copy turned on and a `sync` run done
- **WHEN** every file outside `autodo papers` is read as bytes
- **THEN** STO-007.b SHALL still hold for them, and the files under `autodo papers` SHALL be the documents' original bytes

#### Scenario: STO-017.c Another folder name
- **GIVEN** papers kept in a fake Google Drive, in `autodo papers`
- **WHEN** a user saves the path `Family/Papers` on Google Drive's `Change` sheet and the copy is updated
- **THEN** the same folder SHALL have been moved into a folder `Family` and renamed `Papers`, the documents SHALL be in it and not written again, Google Drive SHALL have received no delete, and the audit log SHALL record `autodo papers` and `Family/Papers`

## ADDED Requirements

### Requirement: STO-022 Moving the papers folder
Saving another papers path SHALL move the papers folder, with everything in it, to the new path, making the folders on the way, and SHALL delete nothing. A path at which a folder already exists, a path inside the vault folder or inside the papers folder, or a name a file system wouldn't take as a folder SHALL be refused and change nothing. A move that fails SHALL keep the old path. Each change is audited with the old and the new path.

#### Scenario: STO-022.a Proton Drive moves the folder with its Inbox
- **GIVEN** a fake Proton Drive CLI with papers kept in `/autodo papers` and a file `scan.pdf` in its Inbox folder
- **WHEN** a user saves the path `Documents/Papers`
- **THEN** the CLI SHALL have been asked to make `Documents` and to move the papers folder there once, and for no trash or delete, the Inbox SHALL list `scan.pdf`, and the inbox folder SHALL be `/Documents/Papers/Inbox`

#### Scenario: STO-022.b A path that is taken or can't be used
- **GIVEN** a fake Proton Drive CLI with papers kept in `/autodo papers` and a folder `/Documents/Papers` already there
- **WHEN** a user saves `Documents/Papers`, `Documents//Papers`, `../Papers`, `a/b/c/d/e/f`, `autodo papers/Old` or a path inside the vault folder
- **THEN** each SHALL be refused, the first saying that a folder is already there, the CLI SHALL have been asked for no move, and the papers folder SHALL stay `autodo papers`
