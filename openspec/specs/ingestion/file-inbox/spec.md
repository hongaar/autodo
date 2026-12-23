# ingestion/file-inbox Specification

## Purpose

One place for files that don't come by mail: uploaded on the File inbox page, or dropped in the
inbox folder of the user's cloud storage. Each file is kept as a raw object and taken once (P4),
placed in a scope by the user or by `scope.assign`, and routed like a mail attachment: bank
statements to the ledger, everything else to the document archive. Files from the folder are moved
to its archive folder with an undoable tool; nothing there is ever deleted (P3).

## Requirements

### Requirement: INB-001 The file inbox
The `inbox` module SHALL be declared. Each file that comes in SHALL be kept as a raw object (ING-009) and recorded as an item of kind `inbox_file` in one scope, with its name, origin (`upload` by a user, or `cloud folder` with its path), size, sha256 and arrival time. A file whose content the inbox already took SHALL be recorded as a duplicate of the earlier file and SHALL NOT be placed, imported or filed again.

#### Scenario: INB-001.a A file is kept and recorded
- **WHEN** `alex` uploads the PDF `letter-2027-03.pdf` into `Household`
- **THEN** an item of kind `inbox_file` SHALL exist in `Household` with that name, origin `upload` by `alex`, its size and sha256, and its content SHALL be an encrypted object that reads back as the uploaded bytes

#### Scenario: INB-001.b The same content is taken once
- **GIVEN** the PDF `letter-2027-03.pdf` was taken from the inbox folder and filed
- **WHEN** a user uploads the same bytes as `copy.pdf`, and the same bytes appear in the folder as `again.pdf`
- **THEN** both SHALL be listed as duplicates of `letter-2027-03.pdf`, there SHALL still be one document for that content, and no `scope.assign` or `document.extract_fields` call SHALL be made for them

### Requirement: INB-002 Uploading files
The inbox SHALL take uploads of one or more files at once from a logged-in user, for a chosen scope or `Detect automatically`. Adding a paper on Papers (ARC-020) SHALL upload for the area in view. With a chosen scope the files SHALL be placed there without `scope.assign`; with `Detect automatically` each SHALL be placed as in INB-004. An upload SHALL be an action of that user. A file larger than 50 MB SHALL be refused with a reason naming the limit, and nothing of it SHALL be stored.

#### Scenario: INB-002.a Uploading files into a scope
- **GIVEN** the scopes `Household` and `Example BV`
- **WHEN** `alex` uploads a PDF and a CAMT.053 statement together and chooses `Example BV`
- **THEN** both SHALL be `inbox_file` items in `Example BV` attributed to `alex`, the upload SHALL report both received, and no `scope.assign` call SHALL be made

#### Scenario: INB-002.b A file that is too large is refused
- **WHEN** a user uploads a file of 50 MB plus one byte together with a small PDF
- **THEN** the large file SHALL be refused with a reason naming the 50 MB limit, no object or item SHALL exist for it, and the small PDF SHALL be received

#### Scenario: INB-002.c Detecting the scope of an upload
- **GIVEN** the default scope `Household` and a fake model that places the next file in `Example BV` with confidence `0.9`
- **WHEN** `alex` uploads `quote-2027-014.pdf` with `Detect automatically`
- **THEN** a `scope.assign` call SHALL be made for it, the file SHALL belong to `Example BV`, and the upload SHALL be attributed to `alex`

### Requirement: INB-003 The inbox folder
The inbox folder SHALL be `Inbox` in the papers folder of a service with the `inbox` ability (STO-016), or in the folder on this computer (ARC-014). `inbox-sweep` SHALL make it where missing, take each file, except under `archive`, whose path and sha256 it has not taken before, archive it (INB-007), and delete nothing there. Without a place for it, the sweep SHALL read nothing and record a `skipped` run saying why. The default scope SHALL be `papers.inbox_area`, else the default area (SCP-011).

#### Scenario: INB-003.a Files in the folder are picked up
- **GIVEN** papers are kept in Proton Drive, the default scope is `Household`, and the inbox folder holds `Scan 12 March.PDF` and `bank/Statement Q1.xml`
- **WHEN** `inbox-sweep` runs
- **THEN** both files SHALL be `inbox_file` items with origin `cloud folder` and their paths, and the run SHALL be `succeeded` with a message naming 2 new files

#### Scenario: INB-003.b Known files and the archive are not taken again
- **GIVEN** a swept inbox folder whose `Scan 12 March.PDF` stayed in place because `inbox.archive` is `off`, and a file in `Inbox/archive`
- **WHEN** `inbox-sweep` runs again, then `Scan 12 March.PDF` is replaced with other content and `inbox-sweep` runs once more
- **THEN** the second run SHALL take nothing, the third SHALL take the new content as a new file, the file in `Inbox/archive` SHALL never be taken, and the driver SHALL have received no delete

#### Scenario: INB-003.c No folder without the ability
- **GIVEN** papers are kept in Google Drive
- **WHEN** `inbox-sweep` runs
- **THEN** the run SHALL be `skipped` saying the cloud storage that keeps the papers has no inbox folder

#### Scenario: INB-003.e The folder on this computer
- **GIVEN** papers are kept in a temporary folder mounted at `/papers`, a default scope, and `Scan.pdf` in `/papers/Inbox`
- **WHEN** `inbox-sweep` runs
- **THEN** `Scan.pdf` SHALL be taken with origin `cloud folder`, and then be at `/papers/Inbox/archive/Scan.pdf`

#### Scenario: INB-003.f Papers kept only in autodo
- **GIVEN** `papers.copy_to` is `nowhere` and Proton Drive is connected
- **WHEN** `inbox-sweep` runs
- **THEN** it SHALL read nothing from Proton Drive and record a `skipped` run saying papers are kept only in autodo, so files are uploaded in the app

#### Scenario: INB-003.g No area chosen for the inbox
- **GIVEN** papers are kept in Proton Drive in a papers folder without an `Inbox`, the default area is `Household` (SCP-011), and `papers.inbox_area` is not set
- **WHEN** the scheduler's jobs are listed and `inbox-sweep` runs, then `letter.pdf` is put in the `Inbox` and it runs again
- **THEN** `inbox-sweep` SHALL be among the jobs, the first run SHALL make the `Inbox` folder, and the second SHALL take `letter.pdf` into `Household`

### Requirement: INB-004 Detecting a file's scope
A folder file, or an upload with `Detect automatically`, SHALL be stored in the inbox's default scope and placed with `scope.assign` (SCP-007) against every scope's effective context. The request SHALL carry only the file's name, type and size and, unless it is a statement, the first 2000 characters of its text, read locally (OCR for scans and photos, ARC-010), never its bytes. Redaction (RED) and the egress log (LLM-009) SHALL apply.

#### Scenario: INB-004.a A folder file is placed by scope.assign
- **GIVEN** the default scope `Household` and a fake model that places the next file in `Example BV` with confidence `0.9`
- **WHEN** `inbox-sweep` takes `quote-2027-014.pdf` from the folder
- **THEN** the file SHALL belong to `Example BV`, and what it is routed to (INB-005) SHALL be in `Example BV`

#### Scenario: INB-004.b What the model is sent
- **GIVEN** a PDF in the folder with a text of 5000 characters, and a CAMT.053 statement in the folder
- **WHEN** both are placed
- **THEN** the PDF's request SHALL hold its name, type, size and the first 2000 characters of its text and no more, the statement's request SHALL hold its name, type and size and no content, and neither SHALL hold file bytes

#### Scenario: INB-004.c An unsure placement keeps the default scope
- **GIVEN** the default scope `Household` and a fake model that answers with confidence `0.3`
- **WHEN** `inbox-sweep` takes a PDF from the folder
- **THEN** the file SHALL stay in `Household` marked `needs review` with the reason, and it SHALL still be routed (INB-005) in `Household`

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

### Requirement: INB-007 Archiving picked-up files
The `inbox` module SHALL declare the tool `inbox.archive` with effect class `external_reversible` and default level `act_with_undo`. Once a folder file is kept (INB-001), it SHALL be requested under the file's scope autonomy to move the file to the same relative path under `inbox/archive`, adding ` (2)`, ` (3)` and so on before the extension when that name is taken. Its inverse SHALL move the file back. Nothing in the folder SHALL ever be deleted.

#### Scenario: INB-007.a A picked-up file is archived
- **GIVEN** the inbox folder holds `bank/Statement Q1.xml`, and `inbox.archive` is at `act_with_undo`
- **WHEN** `inbox-sweep` takes it
- **THEN** it SHALL be at `inbox/archive/bank/Statement Q1.xml` and no longer at `inbox/bank/Statement Q1.xml`, the action log SHALL hold the move as an action of the assistant with undo, and the driver SHALL have received that move and no other write or delete

#### Scenario: INB-007.b Undo moves the file back
- **GIVEN** an archived file `Scan 12 March.PDF`
- **WHEN** a user undoes the move, and `inbox-sweep` runs
- **THEN** the file SHALL be back at `inbox/Scan 12 March.PDF`, and the sweep SHALL not take it or archive it again

#### Scenario: INB-007.c A taken name gets a number
- **GIVEN** `inbox/archive/scan.pdf` exists and the inbox folder holds another `scan.pdf`
- **WHEN** `inbox-sweep` takes and archives it
- **THEN** it SHALL be moved to `inbox/archive/scan (2).pdf`, and `inbox/archive/scan.pdf` SHALL be unchanged

#### Scenario: INB-007.d Autonomy decides
- **GIVEN** `inbox.archive` at `suggest` in `Household`, and at `off` in `Example BV`
- **WHEN** `inbox-sweep` takes a file placed in each scope
- **THEN** the `Household` file SHALL stay in place with a proposal in `Waiting for you`, and be archived once a user approves it, and the `Example BV` file SHALL stay in place with no proposal
