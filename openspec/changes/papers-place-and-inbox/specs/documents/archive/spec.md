## MODIFIED Requirements

### Requirement: ARC-014 A readable copy of the papers
When `papers.copy_to` is `this_computer` or a connected cloud storage service with the `papers` ability (STO-017), the instance holding the write lease SHALL keep a copy of every document there as its original file, at `<area>/<folder path>/<document name>.<extension>`, and SHALL update it when a document is filed, moved, renamed or removed, within one minute for `this_computer` and within 15 minutes for a service.

#### Scenario: ARC-014.a Papers appear in the folder
- **GIVEN** `papers.copy_to` set to `this_computer` with a temporary folder mounted at `/papers`, and the synthetic PDF `Eneco November.pdf` filed in `Household` under `Bills / Energy`
- **WHEN** a minute has passed
- **THEN** `/papers/Household/Bills/Energy/Eneco November.pdf` SHALL exist with the same bytes as the original

#### Scenario: ARC-014.b The copy follows the archive
- **WHEN** a user moves that document to `Contracts` and later removes it from autodo
- **THEN** the copy SHALL first be at `/papers/Household/Contracts/Eneco November.pdf` and not at its old place, and after the removal SHALL be gone

#### Scenario: ARC-014.c Off by default
- **GIVEN** a new instance with filed documents and a folder mounted at `/papers`
- **WHEN** a day of jobs has run
- **THEN** nothing SHALL have been written to `/papers` or to an `autodo papers` folder in cloud storage

#### Scenario: ARC-014.d On a service that is not the backup
- **GIVEN** the backup goes to a fake Proton Drive, a fake Google Drive is connected too, and `papers.copy_to` is `google_drive`
- **WHEN** the `paper-copy` job runs
- **THEN** the documents SHALL be in Google Drive's papers folder, and nothing SHALL be written to a papers folder in Proton Drive

### Requirement: ARC-015 The copy is one-way
The instance SHALL never read a file from the copy, and SHALL never change or remove a file it did not write there. A file it wrote that was changed or removed outside autodo SHALL be written again at the next update. The copy SHALL never write into the `Inbox` folder at its top (INB-003): an area named `Inbox` SHALL get the folder `Inbox (area)`.

#### Scenario: ARC-015.a The person's own files are left alone
- **GIVEN** a copy in `/papers` and a file `notes.txt` that a test put in `/papers/Household`
- **WHEN** a test overwrites the copy of `Eneco November.pdf` with other bytes and the next update runs
- **THEN** `notes.txt` SHALL be unchanged and not imported, and the copy SHALL hold the original bytes again

#### Scenario: ARC-015.b An area named Inbox
- **GIVEN** a document filed in an area named `Inbox`
- **WHEN** the copy is updated
- **THEN** it SHALL be written under `Inbox (area)/`, and nothing SHALL be written under `Inbox/`

### Requirement: ARC-016 Choosing the place says what it means
Setting `papers.copy_to` to a place SHALL first say that the copy there is not encrypted and that the encrypted backup stays the only backup, and SHALL be audited. A service that is not connected or has no `papers` ability SHALL be refused. Setting it to `nowhere` SHALL ask whether to leave the copies or remove the files autodo wrote. Disconnecting the service that keeps the papers SHALL set it to `nowhere` and leave the files.

#### Scenario: ARC-016.a Picking a place
- **WHEN** a user sets `papers.copy_to` to `google_drive`, with Google Drive connected, through `PUT /api/settings/papers.copy_to` without confirming, then with confirming
- **THEN** the first SHALL be refused with the code `confirm_unencrypted` and change nothing, and the second SHALL set it and record it in the audit log

#### Scenario: ARC-016.b Turning it off
- **GIVEN** a copy in `/papers` that autodo wrote, and `notes.txt` put there by a test
- **WHEN** a user sets `papers.copy_to` to `nowhere` and chooses to remove the copies
- **THEN** every file autodo wrote SHALL be gone, `notes.txt` SHALL remain, and the audit log SHALL record the change

#### Scenario: ARC-016.c Disconnecting the place
- **GIVEN** papers kept in a fake Google Drive, and Proton Drive not connected
- **WHEN** a user sets `papers.copy_to` to `proton_drive`, then disconnects Google Drive
- **THEN** the first SHALL be refused with the code `unknown`, and after the disconnection `papers.copy_to` SHALL be `nowhere`, the files in Google Drive SHALL remain, and the audit log SHALL record it
