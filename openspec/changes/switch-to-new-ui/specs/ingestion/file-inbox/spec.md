## MODIFIED Requirements

### Requirement: INB-002 Uploading files
The inbox SHALL take uploads of one or more files at once from a logged-in user, for a chosen scope or `Detect automatically`. Adding a paper on Papers (ARC-020) SHALL upload for the area in view. With a chosen scope the files SHALL be placed there without `scope.assign`; with `Detect automatically` each SHALL be placed as in INB-004. An upload SHALL be an action of that user. A file larger than 50 MB SHALL be refused with a reason naming the limit, and nothing of it SHALL be stored.

#### Scenario: INB-002.a Uploading files into a scope
- **GIVEN** the scopes `Household` and `Example BV`
- **WHEN** `alex` uploads a PDF and a CAMT.053 statement together and chooses `Example BV`
- **THEN** both SHALL be `inbox_file` items in `Example BV` attributed to `alex`, the upload SHALL report 2 files received, and no `scope.assign` call SHALL be made

#### Scenario: INB-002.b A file that is too large is refused
- **WHEN** a user uploads a file of 50 MB plus one byte together with a small PDF
- **THEN** the large file SHALL be refused with a reason naming the 50 MB limit, no object or item SHALL exist for it, and the small PDF SHALL be received

#### Scenario: INB-002.c Detecting the scope of an upload
- **GIVEN** the default scope `Household` and a fake model that places the next file in `Example BV` with confidence `0.9`
- **WHEN** `alex` uploads `quote-2027-014.pdf` with `Detect automatically`
- **THEN** a `scope.assign` call SHALL be made for it, the file SHALL belong to `Example BV`, and the upload SHALL be attributed to `alex`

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
- **WHEN** `inbox-sweep` runs
- **THEN** the run SHALL be `skipped` saying the connected cloud storage has no inbox folder

#### Scenario: INB-003.d No sweep without a default scope
- **GIVEN** Proton Drive is connected and no default scope is chosen for the inbox
- **WHEN** `inbox-sweep` runs
- **THEN** it SHALL read nothing from the inbox folder and record a `skipped` run saying a default area for papers must be chosen (`papers.inbox_area`)

### Requirement: INB-005 Routing
A file that a statement source reads (LED-015) SHALL be requested as `ledger.import_statement` (LED-014) in its scope with the inbox file as source, and not filed. Every other file SHALL be requested as `archive.file` (ARC-002), linked `filed_from` the inbox file, with OCR when it has no text (ARC-010). Requests SHALL be the uploader's actions, or the assistant's for folder files. A refused import SHALL mark the file `failed`; a waiting one SHALL be retried by the next sweep.

#### Scenario: INB-005.a Statements are imported
- **GIVEN** a CAMT.053 statement and an MT940 statement, each with 2 entries for an unknown account
- **WHEN** both are taken into `Household`
- **THEN** each account SHALL be created in `Household` with 2 transactions, no document SHALL be filed for either file, and each transaction SHALL name the inbox file as its source

#### Scenario: INB-005.b Other files are filed as documents
- **GIVEN** a PDF invoice, a PNG photo of a synthetic receipt and a `.docx` letter
- **WHEN** they are taken into `Household`
- **THEN** each SHALL be filed as one document with a `filed_from` link to its inbox file, the receipt's extraction input SHALL hold its OCR text, and the letter SHALL be filed without text

#### Scenario: INB-005.c A refused statement is shown with its reason
- **GIVEN** a CAMT.053 statement whose balances do not add up (LED-012)
- **WHEN** it is uploaded
- **THEN** the file SHALL be marked `failed` with the reason, nothing from it SHALL be added to the ledger, and its raw object SHALL be kept

#### Scenario: INB-005.d A waiting extraction is tried again
- **GIVEN** no reachable model for `document.extract_fields`
- **WHEN** `inbox-sweep` takes a PDF, a model becomes reachable, and `inbox-sweep` runs again
- **THEN** the file SHALL be `waiting` and no document SHALL exist after the first run, and one document SHALL exist after the second

## REMOVED Requirements

### Requirement: INB-006 The File inbox page
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: The state of an added file is reported by the Papers API (ARC-020); the inbox folder's place is shown in Connections. A list of all inbox files gets its own issue.

