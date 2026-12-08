## MODIFIED Requirements

### Requirement: INB-001 The file inbox
The `inbox` module SHALL be declared. Each file that comes in SHALL be kept as a raw object (ING-009) and recorded as an item of kind `inbox_file` in one scope, with its name, origin (`upload` by a user, `Google Drive` picked by a user, or `cloud folder` with its path), size, sha256 and arrival time. A file whose content the inbox already took SHALL be recorded as a duplicate of the earlier file and SHALL NOT be placed, imported or filed again.

#### Scenario: INB-001.a A file is kept and recorded
- **WHEN** `alex` uploads the PDF `letter-2027-03.pdf` into `Household`
- **THEN** an item of kind `inbox_file` SHALL exist in `Household` with that name, origin `upload` by `alex`, its size and sha256, and its content SHALL be an encrypted object that reads back as the uploaded bytes

#### Scenario: INB-001.b The same content is taken once
- **GIVEN** the PDF `letter-2027-03.pdf` was taken from the inbox folder and filed
- **WHEN** a user uploads the same bytes as `copy.pdf`, and the same bytes appear in the folder as `again.pdf`
- **THEN** both SHALL be listed as duplicates of `letter-2027-03.pdf`, there SHALL still be one document for that content, and no `scope.assign` or `document.extract_fields` call SHALL be made for them

#### Scenario: INB-001.c Picked files have their own origin
- **GIVEN** Google Drive is connected
- **WHEN** `alex` picks `invoice-2027-07.pdf` in the Google Drive picker
- **THEN** its `inbox_file` item SHALL have origin `Google Drive` picked by `alex`, and the `File inbox` page SHALL show that origin

### Requirement: INB-003 The inbox folder
While cloud storage with the `inbox` ability (STO-016) is connected and the inbox has a default scope, the `inbox-sweep` job SHALL take each file in the vault folder's `inbox` folder, at any depth except under `inbox/archive`, whose path and sha256 it has not taken before, and then archive it (INB-007). autodo SHALL NOT delete anything in that folder. Without the ability or a default scope, the sweep SHALL read nothing and record a `skipped` run saying why.

#### Scenario: INB-003.a Files in the folder are picked up
- **GIVEN** Proton Drive is connected, the default scope is `Household`, and the inbox folder holds `Scan 12 March.PDF` and `bank/Statement Q1.xml`
- **WHEN** `inbox-sweep` runs
- **THEN** both files SHALL be `inbox_file` items with origin `cloud folder` and their paths, and the run SHALL be `succeeded` with a message naming 2 new files

#### Scenario: INB-003.b Known files and the archive are not taken again
- **GIVEN** a swept inbox folder whose `Scan 12 March.PDF` stayed in place because `inbox.archive` is `off`, and a file in `inbox/archive`
- **WHEN** `inbox-sweep` runs again, then `Scan 12 March.PDF` is replaced with other content and `inbox-sweep` runs once more
- **THEN** the second run SHALL take nothing, the third SHALL take the new content as a new file, the file in `inbox/archive` SHALL never be taken, and the driver SHALL have received no delete

#### Scenario: INB-003.c No folder without the ability
- **GIVEN** Google Drive is connected
- **WHEN** a user opens the `File inbox` page, and `inbox-sweep` runs
- **THEN** the page SHALL say that Google Drive shows autodo only the files it created or that a user picked, so files are added with the upload form or `Choose from Google Drive`, and the run SHALL be `skipped` saying the connected cloud storage has no inbox folder

#### Scenario: INB-003.d No sweep without a default scope
- **GIVEN** Proton Drive is connected and no default scope is chosen for the inbox
- **WHEN** `inbox-sweep` runs
- **THEN** it SHALL read nothing from the inbox folder and record a `skipped` run saying a default scope must be chosen on the `File inbox` page

## ADDED Requirements

### Requirement: INB-008 Adding files from Google Drive
While the connected cloud storage has the `pick` ability (STO-017), the `File inbox` page SHALL offer `Choose from Google Drive`, which opens the picker page. Files a user picks there SHALL be read through the driver and taken exactly like an upload (INB-002), as that user's action. autodo SHALL NOT write, move or delete anything in Google Drive.

#### Scenario: INB-008.a Picking files from Google Drive
- **GIVEN** Google Drive is connected and a fake picker that returns the files `invoice-2027-07.pdf` and `camt053-2027-07.xml`
- **WHEN** `alex` chooses `Example BV`, opens `Choose from Google Drive` and picks both files
- **THEN** both SHALL be `inbox_file` items in `Example BV` with origin `Google Drive` attributed to `alex`, the page SHALL confirm 2 files were received, no `scope.assign` call SHALL be made, and the driver SHALL have received two reads and no write, move or delete

#### Scenario: INB-008.b Picked files are checked like uploads
- **GIVEN** an inbox that already took the bytes of `letter-2027-03.pdf`
- **WHEN** a user picks a copy of those bytes, a file of 50 MB plus one byte, and a Google Docs document
- **THEN** the copy SHALL be listed as a duplicate of `letter-2027-03.pdf`, the large file SHALL be refused with a reason naming the 50 MB limit, the Google Docs document SHALL be refused with a reason saying it has no file content to take, and no object or item SHALL exist for the last two

#### Scenario: INB-008.c No picker without Google Drive
- **GIVEN** Proton Drive is connected, or Google Drive is connected in a build without picker settings
- **WHEN** a user opens the `File inbox` page, and requests the picker page directly
- **THEN** the page SHALL show no `Choose from Google Drive`, and the picker page SHALL answer that the connected cloud storage cannot pick files, loading nothing from another host
