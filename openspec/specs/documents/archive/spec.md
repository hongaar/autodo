# documents/archive Specification

## Purpose

Documents filed from mail, per scope, in folders that filing shapes (with subjects as folders):
the encrypted file and, for scans and photos, a local OCR copy; its type and fields read by a model; what it
supersedes; contracts' end dates as deadlines; and business records kept for seven years (P13). Amounts are exact
minor units; filing moves no money (P3).

## Requirements

### Requirement: ARC-001 Documents
A document SHALL be an item of kind `document` in exactly one scope, with a title, a type (`invoice`, `receipt`, `contract`, `statement`, `policy`, `letter`, `manual` or `other`), and optional date, counterparty, amount (integer minor units and an ISO 4217 currency) and end date. Its file SHALL be kept as an encrypted, content-addressed object (ING-009). An invoice SHALL be marked `finance candidate`.

#### Scenario: ARC-001.a A filed invoice
- **WHEN** a PDF invoice of `Example Plumbing` for `EUR 123.45` dated `2027-01-20` is filed in `Household`
- **THEN** the document SHALL hold type `invoice`, amount `12345` `EUR`, that counterparty and date, be marked `finance candidate`, and its file SHALL be an encrypted object

### Requirement: ARC-002 The archive.file tool
The `archive` module SHALL declare the tool `archive.file` with effect class `internal` and default level `act_with_undo`. It SHALL file one file of an item as a document with a link `filed_from` to that item, and SHALL file the same file of the same item at most once. Its inverse SHALL remove the document and any folder the filing created while it is empty; the encrypted objects SHALL stay (P13). The link type `filed_from` SHALL be declared from a document to any item.

#### Scenario: ARC-002.a Filing twice files once
- **GIVEN** a mail with one PDF attachment, filed once
- **WHEN** `archive.file` is requested again for the same attachment
- **THEN** there SHALL still be one document for it, with one `filed_from` link to the mail

#### Scenario: ARC-002.b Undo removes the document, not the file
- **WHEN** a user undoes the filing
- **THEN** the document SHALL no longer be listed, and the encrypted object SHALL still exist

#### Scenario: ARC-002.c Undo also removes a folder the filing created
- **GIVEN** a document filed in the new folder `Insurance / Travel` (ARC-008.b)
- **WHEN** a user undoes the filing
- **THEN** the folder `Insurance / Travel` SHALL no longer exist, and `Insurance` SHALL remain

### Requirement: ARC-003 The document.extract_fields workload
The `archive` module SHALL declare `document.extract_fields` (LLM-001) returning type, title, date, counterparty, amount and currency, end date, folder (ARC-008) and superseded document (ARC-024), with a confidence. Its input SHALL be the source's summary, the file's text up to 4000 characters, and the scope's effective context. Amounts SHALL be parsed as money (LED-009). It SHALL ship a synthetic eval set with at least 2 cases per type.

#### Scenario: ARC-003.a Fields from the answer
- **GIVEN** a fake model that answers type `invoice`, amount `123.45` `EUR` and confidence `0.9`
- **WHEN** a PDF is filed
- **THEN** the document SHALL hold amount `12345` `EUR`, and the model's input SHALL hold the PDF's text and no file bytes

#### Scenario: ARC-003.b An unsure answer files without fields
- **GIVEN** a fake model that answers with confidence `0.3`, or an amount `12,3.4`
- **WHEN** a PDF is filed
- **THEN** it SHALL be filed with type `other`, no extracted fields, and marked `needs review`

#### Scenario: ARC-003.c The eval set covers every type
- **WHEN** a developer runs the harness for `document.extract_fields`
- **THEN** its eval set SHALL be run, with at least 2 synthetic cases of each type

#### Scenario: ARC-003.d Folder and supersedes are kept only if valid
- **GIVEN** a fake model that answers folder `A / B / C / D` and supersedes a document of another scope
- **WHEN** a PDF is filed
- **THEN** it SHALL be filed in `Unsorted` with no `supersedes` link, and its other fields SHALL be kept

#### Scenario: ARC-003.e Amounts use the currency's decimals
- **GIVEN** fake models that answer amount `1500` `JPY`, `12.345` `KWD`, `1.234` `EUR` and `10.00` `XYZ`
- **WHEN** a PDF is filed for each
- **THEN** the first two SHALL hold `1500` `JPY` and `12345` `KWD`, shown as `1500` and `12.345`, and the last two SHALL be filed with type `other`, no extracted fields, and marked `needs review`

### Requirement: ARC-004 Contracts become a deadline and a todo
When a contract or a policy (SUB-011) not of kind `energy`, `phone` or `internet` is filed with an end date, the `archive` module SHALL record the fact `contract.end_date` with that date in the document's scope, sourced from the document: a `date` key labelled `Decide on renewal` with a deadline rule of 60 days (SBJ-002), so it is a deadline (TSK-001) that gets its todo when it comes up (TSK-003). The `archive` module SHALL NOT create a todo of its own.

#### Scenario: ARC-004.a A contract with an end date
- **GIVEN** today is `2027-01-15` and `todo.create` at `act_with_undo` in `Household`
- **WHEN** a contract `Daycare contract` ending `2027-03-01` is filed in `Household`
- **THEN** `Household` SHALL hold the fact `contract.end_date` `2027-03-01` with the document as source, the deadline SHALL be `upcoming`, and exactly one todo `Decide on renewal: Daycare contract` due `2027-03-01` SHALL follow up the fact and the document

#### Scenario: ARC-004.b An energy contract gets no renewal deadline
- **GIVEN** today is `2027-01-15`
- **WHEN** a contract of kind `energy` ending `2027-03-01` is filed in `Household`
- **THEN** no fact `contract.end_date` SHALL exist for it

### Requirement: ARC-005 Listing documents and correcting fields
The archive SHALL list a scope's documents by folder, newest first, filterable by type and by `finance candidate`. A user SHALL be able to correct a document's fields (ARC-021); editing fields extracted by a workload SHALL record an episode `corrected` (MEM-003).

#### Scenario: ARC-005.a Listing and filtering
- **GIVEN** an invoice, a contract and a letter in `Household`
- **WHEN** the archive lists `Household` filtered on `finance candidate`
- **THEN** only the invoice SHALL be listed

#### Scenario: ARC-005.b Correcting a field
- **GIVEN** an invoice whose amount was extracted as `12345` `EUR`
- **WHEN** `alex` sets the amount to `123.40`
- **THEN** it SHALL hold `12340` `EUR`, and its scope SHALL get an episode `corrected`

### Requirement: ARC-007 Taxonomy bootstrap
When a document is filed in a scope without folders, the `archive` module SHALL ask the workload `archive.taxonomy` (profile `identifiers_and_entities`) for 3 to 12 top-level folder names from the scope's context, and request the tool `archive.folders` (effect `internal`, default `act_with_undo`) to create them before the document is filed. A scope with folders SHALL NOT be bootstrapped. An unsure answer SHALL create nothing.

#### Scenario: ARC-007.a Bootstrap in an empty scope
- **GIVEN** `Household` without folders, and a fake model that proposes `Insurance`, `Housing` and `Taxes`
- **WHEN** a policy is filed in `Household`
- **THEN** those 3 folders SHALL exist, the action log SHALL record one `archive.folders` action, and undoing it SHALL remove them and move the document to `Unsorted`

#### Scenario: ARC-007.b No bootstrap where folders exist
- **GIVEN** `Household` with the folder `Papers`
- **WHEN** a document is filed in `Household`
- **THEN** `archive.taxonomy` SHALL NOT be called and no folder SHALL be created other than one named by the filing (ARC-008)

### Requirement: ARC-008 Filing adopts and extends folders
`document.extract_fields` SHALL receive the scope's folder paths and MAY answer a folder: an existing path, or one new folder under an existing folder or the root. `archive.file` SHALL file the document there, creating the new folder. Any other answer SHALL file it in `Unsorted`. A user moving a document to another folder SHALL be recorded as a correction like editing fields (ARC-005).

#### Scenario: ARC-008.a Filing into an existing folder
- **GIVEN** `Household` with `Insurance` and `Housing`, and a fake model that answers folder `Insurance`
- **WHEN** a policy is filed
- **THEN** it SHALL sit in `Insurance`, and the model's input SHALL hold both folder paths

#### Scenario: ARC-008.b Extending with a new folder
- **GIVEN** `Household` with `Insurance`, and a fake model that answers folder `Insurance / Travel`
- **WHEN** a policy is filed
- **THEN** the folder `Insurance / Travel` SHALL exist, and the document SHALL sit in it

#### Scenario: ARC-008.c Moving a document is a correction
- **GIVEN** a document filed by the workload in `Insurance`
- **WHEN** `alex` moves it to `Housing`
- **THEN** it SHALL sit in `Housing`, its scope SHALL get an episode `corrected`, the call SHALL record `disagree`, and a personal eval case SHALL hold folder `Housing`

### Requirement: ARC-009 Subjects as folders
A folder MAY stand for a subject of its scope and SHALL show the name of that subject, or of the one it was merged into. At most one folder of a scope SHALL stand for a subject. When a document or the item it is filed from is `about` a subject of the document's scope, it SHALL be filed in that subject's folder or a folder inside it, which SHALL be created at the root when missing. A document filed in a subject folder SHALL get an `about` link to the subject.

#### Scenario: ARC-009.a A document about a subject goes to its folder
- **GIVEN** the subject `Family car` in `Household`, and a mail `about` it with a PDF, and a fake model that answers folder `Insurance`
- **WHEN** the PDF is filed
- **THEN** a folder for `Family car` SHALL exist at the root of `Household`, the document SHALL sit in it with an `about` link to `Family car`

#### Scenario: ARC-009.b A subject folder follows a merge
- **GIVEN** a folder for the subject `Family car`
- **WHEN** a user merges `Family car` into the subject `Blue car`
- **THEN** the folder SHALL be named `Blue car`

### Requirement: ARC-010 Local OCR
A PDF without a text layer, and a JPEG or PNG, SHALL be read by the local OCR engine (Tesseract `nld` and `eng`, at most 20 pages, at most 120 seconds) before extraction, with no network access. The OCRed PDF SHALL be kept as a second encrypted object next to the original, which SHALL stay unchanged (P4). When OCR fails, the file SHALL be filed without text.

#### Scenario: ARC-010.a A scanned PDF is read by OCR
- **GIVEN** an image-only PDF of a synthetic Dutch letter
- **WHEN** it is filed
- **THEN** the model's input SHALL hold the letter's text, the document SHALL hold the original and the OCRed PDF, and the original object SHALL hold the bytes that were filed

#### Scenario: ARC-010.b A photo is read by OCR
- **GIVEN** a PNG of a synthetic receipt
- **WHEN** it is filed
- **THEN** the model's input SHALL hold the receipt's text

#### Scenario: ARC-010.c OCR failure files without text
- **GIVEN** an OCR engine that fails
- **WHEN** an image-only PDF is filed
- **THEN** it SHALL be filed without text and without an OCRed object

### Requirement: ARC-012 Retention of business records
Invoices, receipts and statements SHALL be business records, kept until 31 December of the seventh year after their date, or after the filing date when they have none (P13). Each document SHALL carry its keep-until date. The tool `archive.remove` (effect `internal`, default `act_with_undo`) SHALL remove a document and be undoable; it SHALL refuse a business record before its keep-until date. No document's file object SHALL be deleted.

#### Scenario: ARC-012.a Keep-until of a business record
- **WHEN** an invoice dated `2027-01-20` is filed
- **THEN** it SHALL be kept until `2034-12-31`

#### Scenario: ARC-012.b Removing a business record too early is refused
- **GIVEN** today is `2030-06-01` and the invoice dated `2027-01-20`
- **WHEN** `alex` removes it
- **THEN** it SHALL be refused, naming `2034-12-31`, and the invoice SHALL still be listed

#### Scenario: ARC-012.c Removing a letter, and undoing it
- **GIVEN** a letter in `Household`
- **WHEN** `alex` removes it, and then undoes the removal
- **THEN** it SHALL first no longer be listed while its object still exists, and then be listed again in its folder

### Requirement: ARC-013 VAT lines in the extraction
For an invoice or receipt, `document.extract_fields` SHALL also return its direction, `sales` or `purchase` as seen from the scope, and its VAT lines (VAT-003), with amounts parsed as money (LED-009) in the document's currency. The archive SHALL keep them with the document's extracted fields. Its eval set SHALL hold at least 2 synthetic cases of each VAT kind, for sales and for purchases.

#### Scenario: ARC-013.a Direction and VAT lines from the answer
- **GIVEN** a fake model that answers type `invoice`, amount `121.00` `EUR`, direction `sales`, one line `21%` `domestic` with net `100.00` and VAT `21.00`, and confidence `0.9`
- **WHEN** a PDF is filed in `Example BV`
- **THEN** the extraction kept with the document SHALL hold direction `sales` and that line in minor units, and the model's input SHALL hold the charter of `Example BV`

#### Scenario: ARC-013.b The eval set covers every VAT kind
- **WHEN** the evals of a model are run
- **THEN** the `document.extract_fields` eval set SHALL hold at least 2 synthetic cases of each VAT kind for sales and for purchases

#### Scenario: ARC-013.c VAT lines use the document's currency decimals
- **GIVEN** fake models that answer an invoice of `1210` `JPY` with one line `10%` `domestic`, net `1100` and VAT `110`, and an invoice of `121.00` `EUR` with one line `21%` `domestic`, net `100.00` and VAT `21.005`
- **WHEN** a PDF is filed for each
- **THEN** the first extraction SHALL hold net `1100` and VAT `110`, and the second SHALL hold no VAT lines but a reason naming the VAT amount

### Requirement: ARC-017 Folders across areas
The Papers API SHALL return the top-level folders (ARC-023) of the areas in view as tiles with the number of papers in them and below them, for the year chosen. With more than one area in view, folders with the same name at the same place in different areas SHALL be one tile, with the counts added up. A folder SHALL return its subfolders the same way, and the name of its parent.

#### Scenario: ARC-017.a Bills in two areas are one tile
- **GIVEN** the folder `Bills` with 3 papers of 2026 in `Household` and the folder `bills` with 2 papers of 2026 in `Business`
- **WHEN** the Papers API lists the folders for all areas and 2026
- **THEN** there SHALL be one tile `Bills` with the count 5

#### Scenario: ARC-017.b A subfolder knows its parent
- **GIVEN** the folder `Bills` with the subfolder `Energy`
- **WHEN** the Papers API returns `Energy`
- **THEN** it SHALL name `Bills` as its parent

### Requirement: ARC-018 The year switch
A paper's year SHALL be the year of its date, or of the day it was filed when it has none. The Papers API SHALL take a year: the current one, the one before, `older` for every year before that, or none for all years. Without a year it SHALL count and list all years. The screen SHALL start at the current year, and pressing the chosen year again SHALL show all years.

#### Scenario: ARC-018.a Older
- **GIVEN** today is `2026-12-09` and papers dated `2026-03-01`, `2025-06-20` and `2023-01-10`, and one without a date filed on `2026-12-08`
- **WHEN** the Papers API lists `2026`, `2025` and `older`
- **THEN** `2026` SHALL hold the first and the undated one, `2025` the second, and `older` the third

### Requirement: ARC-019 Just in
The Papers API SHALL return the papers filed in the last 7 days in the areas in view, newest first, at most 5, each with its title, its folder, its area and one fact (amount, or the date it is about).

#### Scenario: ARC-019.a The newest papers
- **GIVEN** today is `2026-12-09` and 7 papers filed since `2026-12-03`, and one filed on `2026-11-20`
- **WHEN** the Papers API returns Just in
- **THEN** it SHALL list the 5 newest of the 7, newest first, and not the one of `2026-11-20`

### Requirement: ARC-020 Adding a paper
A user SHALL be able to add a file on Papers. It SHALL go into the file inbox as an upload (INB-001) in the area in view, or in all areas the default area, and be filed as every inbox file is. The API SHALL report its state, `reading` and then `filed` with its folder, or `duplicate` naming the earlier paper, or `failed` with an error code.

#### Scenario: ARC-020.a Reading, then filed
- **GIVEN** a fake model that reads a synthetic PDF as a bill from `Eneco` for folder `Bills/Energy`
- **WHEN** `alex` adds it on Papers with `Household` in view
- **THEN** its state SHALL first be `reading`, and then `filed` in `Household`, `Bills/Energy`

#### Scenario: ARC-020.b The same file twice
- **GIVEN** the paper of ARC-020.a
- **WHEN** `alex` adds the same file again
- **THEN** its state SHALL be `duplicate`, naming the first paper, and nothing SHALL be filed again

### Requirement: ARC-021 A paper, opened
The Papers API SHALL return for one paper: its file to show in the browser, what was read in it (type, who, amount, dates) with which of those a user corrected, the items it is linked to (the mail it came from, the payments that pay it, REC-001), and where it was put and why: area, folder and the reason of the filing action. Correcting a field SHALL work as on the document's page (ARC-005).

#### Scenario: ARC-021.a Opened and corrected
- **GIVEN** the paper `Eneco, bill for November` read as `€ 142,10`, filed from a mail and paid by one transaction
- **WHEN** `alex` opens it and corrects the amount to `€ 124,10`
- **THEN** the answer SHALL have held the amount, the mail, the payment, the folder and the reason, and after the correction the amount SHALL be `€ 124,10`, marked corrected, with an episode `corrected`

### Requirement: ARC-022 The Papers screen
The app SHALL have a Papers place: `Add a paper` with its result right under it, the folders as equally high tiles with counts, the year switch, and Just in. A folder SHALL show its subfolders as outlined tiles, its papers, the year switch, and a way back that names its parent. Its find field SHALL search in papers (SRH-014).

#### Scenario: ARC-022.a Into a folder and back
- **GIVEN** the synthetic world
- **WHEN** a user opens Papers, presses the tile `Bills`, then `Energy`, opens a paper, closes it and goes back
- **THEN** `Energy` SHALL show its papers and a way back named `Bills`, the paper SHALL open in place, and going back SHALL show `Bills` with its subfolders

#### Scenario: ARC-022.b Folders with long names
- **GIVEN** folders named `Correspondentie`, `Bankzaken en overzichten` and one with a name of ten words
- **WHEN** a user opens Papers on a phone and on a wide screen
- **THEN** every folder SHALL be equally high, no name SHALL take more than three lines, and `Correspondentie` SHALL be on one line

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

### Requirement: ARC-016 Choosing the place says what it means
Setting `papers.copy_to` to a place SHALL first say that the copy there is not encrypted, that the encrypted backup stays the only backup, and that changes made there come back into autodo, and SHALL be audited. A service not connected or without the `papers` ability SHALL be refused. `nowhere` SHALL ask whether to leave the copies or remove the files autodo wrote. Disconnecting the service that keeps the papers SHALL set it to `nowhere` and leave the files.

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

### Requirement: ARC-023 Folders
Each scope SHALL have a tree of folders made by filing (ARC-007 to ARC-009), at most 3 deep, with names of 1 to 80 characters unique among siblings ignoring case. Every document SHALL sit in one folder of its own scope, or in its root, shown as `Unsorted`. A folder, other than a subject's, that a move or removal of a document leaves empty SHALL be removed, and so SHALL its emptied parents; undoing brings them back.

#### Scenario: ARC-023.a A move empties a folder
- **GIVEN** the folder `Insurance / Travel` holding one document, and `Insurance` holding nothing else
- **WHEN** `alex` moves the document to `Housing`
- **THEN** neither `Insurance / Travel` nor `Insurance` SHALL exist, and after `alex` undoes the move both SHALL exist again with the document in `Insurance / Travel`

#### Scenario: ARC-023.b A folder that still holds something stays
- **GIVEN** the folder `Insurance` holding two documents
- **WHEN** `alex` removes one of them
- **THEN** `Insurance` SHALL remain with the other document

### Requirement: ARC-024 Supersedes
`document.extract_fields` SHALL see the title, type and date of the 10 newest documents of the scope with the same counterparty, and MAY answer which one the new document supersedes. `archive.file` SHALL then link the new one `supersedes` the old one. When both are contracts, the old `contract.end_date` fact SHALL be replaced by the new one (TSK-005). A superseded document SHALL name its successor and be left out of the archive's lists unless asked.

#### Scenario: ARC-024.a A renewed contract supersedes the old one
- **GIVEN** the contract `Energy contract 2026` with an open todo `Decide on renewal: Energy contract 2026`, and a fake model that answers it is superseded
- **WHEN** the contract `Energy contract 2027` of the same counterparty is filed
- **THEN** it SHALL be linked `supersedes` the old one, the old one SHALL name its successor, and the old renewal todo SHALL be done

#### Scenario: ARC-024.b Superseded documents are hidden
- **GIVEN** a contract superseded by a newer one
- **WHEN** the archive lists the documents, and then lists them with superseded documents
- **THEN** the old contract SHALL first be hidden and then listed as superseded

### Requirement: ARC-025 Moving and removing a paper
The Papers API SHALL move a paper within its area, to an existing folder or one new folder as filing may (ARC-008), as a correction (ARC-008.c), and remove it through `archive.remove` (ARC-012) with undo. An opened paper SHALL offer `Move to another folder` (a folder, a subfolder or a new folder) and `Remove`, or, for a business record before its keep-until date, say until when it is kept. A move and a removal SHALL each leave a done line with `Undo`.

#### Scenario: ARC-025.a Moving into a new folder
- **GIVEN** the paper `Eneco, bill for November` in `Household` under `Bills / Energy`
- **WHEN** `alex` opens it, presses `Move to another folder`, picks `Bills`, types the new folder `Water` and moves it
- **THEN** it SHALL sit in `Bills / Water`, the screen SHALL show `Moved to Bills, Water.` with `Undo`, and its scope SHALL get an episode `corrected`

#### Scenario: ARC-025.b Removing a paper, and undoing it
- **GIVEN** a letter in `Household`
- **WHEN** `alex` opens it, presses `Remove`, and then presses `Undo`
- **THEN** it SHALL first no longer be listed, with a done line naming it, and then be listed again in its folder

#### Scenario: ARC-025.c A business record says until when it is kept
- **GIVEN** today is `2026-12-09` and an invoice dated `2026-12-01`
- **WHEN** `alex` opens it
- **THEN** the screen SHALL say it is kept until `31 Dec 2033` and offer no `Remove`, and removing it through the API SHALL be refused naming that date

#### Scenario: ARC-025.d A move to no possible place is refused
- **GIVEN** a paper in `Household` under `Housing`, and the folder `Insurance / Travel / Europe`
- **WHEN** the Papers API is asked to move it to `Insurance / Travel / Europe / Spain`, or to `Pets / Dogs` where there is no `Pets`
- **THEN** it SHALL be refused and the paper SHALL stay where it was

### Requirement: ARC-027 Moving a paper to another area
The Papers API SHALL move a paper to another area (SCP-006), undoable. Without a folder it SHALL keep its folder path there, and the folders it needs SHALL be made there. With more than one area, an opened paper SHALL offer `Move to another area` beside `Move to another folder` (ARC-025): a button per other area, which moves it there at once in the same folder; the done line SHALL name the area.

#### Scenario: ARC-027.a Moving to another area keeps the folder
- **GIVEN** the paper `Tandartspraktijk Linde, bill 2026-1187` in `Household` under `Bills / Health`, and the area `Business` without a folder `Bills`
- **WHEN** the Papers API is asked to move it to `Business` without a folder
- **THEN** it SHALL sit in `Business` under `Bills / Health`, and the audit log SHALL record the move

#### Scenario: ARC-027.b Picking a folder in the other area
- **GIVEN** the areas `Household` and `Business`, the paper of ARC-027.a, and the folder `Receipts / Costs` in `Business`
- **WHEN** `alex` opens it, presses `Move to another area` and `Business`, and then moves it to another folder, `Receipts` and `Costs`
- **THEN** the screen SHALL first show `Moved to Business, Bills, Health.` with `Undo`, and then the paper SHALL sit in `Business` under `Receipts / Costs`

### Requirement: ARC-026 Inbox folder files that need a look
The Papers API SHALL return the files taken from the Inbox folder (INB-003) in the last 7 days that need a look, in the areas in view, newest first: `not added` for a file marked `failed` (INB-005), saying whether it is a bank statement; `waiting` for a file marked `waiting`; and `check` for a filed file whose area `scope.assign` was unsure of (INB-004.c) and that no user has answered, with its paper and that paper's folder. Uploads, duplicates and files filed without doubt SHALL NOT be listed.

#### Scenario: ARC-026.a What needs a look
- **GIVEN** the areas `Household` and `Example BV`, and from the Inbox folder into `Household`: a statement whose balances do not add up taken 2 days ago, a PDF filed without doubt and a duplicate of it, a PDF that `scope.assign` placed with confidence `0.3` and that was filed under `Letters`, then a PDF waiting for a model, and a statement whose balances do not add up taken 8 days ago; and an upload that failed
- **WHEN** the Papers API returns the home for all areas, and for `Example BV`
- **THEN** for all areas it SHALL list three files, newest first: the waiting PDF as `waiting`, the unsure PDF as `check` with its paper and the folder `Letters`, and the recent statement as `not added` marked a statement; and for `Example BV` it SHALL list none

### Requirement: ARC-028 Answering which area an Inbox folder file is for
A user SHALL answer a `check` file (ARC-026) with an area. Its own area SHALL clear the doubt; another area SHALL move the file and the papers filed from it there, each keeping its folder (ARC-027). Undoing an answer SHALL put the area, the folder and the doubt back.

#### Scenario: ARC-028.a Yes keeps it where it is
- **GIVEN** the unsure PDF of ARC-026.a
- **WHEN** `alex` answers `Household` for it
- **THEN** it and its paper SHALL stay in `Household` and the PDF SHALL no longer be listed; and after `alex` undoes the answer it SHALL be listed as `check` again

#### Scenario: ARC-028.b Another area moves it with its paper
- **GIVEN** the unsure PDF of ARC-026.a, and `Example BV` without a folder `Letters`
- **WHEN** `alex` answers `Example BV` for it
- **THEN** the file and its paper SHALL belong to `Example BV`, the paper SHALL sit in `Letters` there, and the file SHALL no longer be listed; and after `alex` undoes the answer the file and the paper SHALL be in `Household` under `Letters`, and the file SHALL be listed as `check` again

### Requirement: ARC-029 Inbox folder files on Papers
Papers SHALL show the files of ARC-026 under `From your Inbox folder`, below `Add a paper`, and its summary line SHALL count them instead of saying that everything is filed. A `check` file SHALL offer `Yes, <its area>` and `Move to another area`, which shows a button per other area that moves it at once, as an opened mail does (MTR-029). An answer SHALL leave a done line with `Undo`.

#### Scenario: ARC-029.a Answering on Papers
- **GIVEN** the areas `Household` and `Business`, and three files from the Inbox folder that need a look, one of them a `check` file in `Household`
- **WHEN** a user opens Papers, presses `Move to another area` on the `check` file, then `Business`
- **THEN** the summary line SHALL first say that 3 files from the Inbox folder need a look, the file SHALL have offered `Yes, Household`, and after the move a done line SHALL name `Business` with `Undo` and the summary line SHALL say 2

### Requirement: ARC-030 A paper's sheet
The Papers API SHALL return with an opened paper the cards of the open todos that follow it up, put off or not. An opened paper SHALL show, in this order: In short, drawn as the paper itself with its kind, who it is from, its date and its amount, and `Open the original` under it; its question from Today (BRF-025); its todos, each done or put off right there; Related, the items it is linked to; and where it was put and why. Pressing a value in In short SHALL let the user correct it (ARC-021).

#### Scenario: ARC-030.a A paper's todos come with it
- **GIVEN** the paper `Dentist, bill 2026-1187` followed up by the open todo `Pay the dentist` and the done todo `File the dentist bill`
- **WHEN** a user opens it through the API
- **THEN** the answer SHALL hold the card of `Pay the dentist` and SHALL NOT hold the done todo

#### Scenario: ARC-030.b The paper in short, corrected, and its todo done
- **GIVEN** the paper `Eneco, bill for November` read as an invoice of `€ 142,10`, followed up by the todo `Check the meter reading`
- **WHEN** a user opens it, presses the amount and corrects it to `€ 124,10`, then presses the todo's done button
- **THEN** In short SHALL say it is an invoice from Eneco and show `€ 124,10`, there SHALL be no table of what was read, and the todo SHALL be done with a way to undo it

### Requirement: ARC-031 Events from papers
`document.extract_fields` SHALL also return the events the paper names (0 to 3), with the same fields and confidence as MTR-031. Filing the paper SHALL request each as `event.create` following up the paper; one below the threshold SHALL be proposed (EVT-004). Its eval set SHALL gain at least 4 event cases, one with no event.

#### Scenario: ARC-031.a An appointment letter
- **GIVEN** a fake model that answers type `letter` with the event `Signing at the notary` on `2026-12-11` from `14:30` to `15:30` with confidence `0.9`
- **WHEN** the PDF is filed
- **THEN** the event SHALL be `planned` and follow up the paper

#### Scenario: ARC-031.b A paper with no event
- **GIVEN** a fake model that answers an invoice with no events
- **WHEN** the PDF is filed
- **THEN** no `event.create` SHALL be requested

### Requirement: ARC-032 The thing a paper is about
For an invoice, a receipt or a manual, `document.extract_fields` (ARC-003) SHALL also return the thing it is about when that is a durable good, as a short name and a kind, and for an invoice or receipt the date its warranty ends when the paper states one. A date that does not parse SHALL be left out; the other fields SHALL be kept.

#### Scenario: ARC-032.a The thing bought and its warranty
- **GIVEN** a fake model that answers type `receipt`, item `Bosch dishwasher` of kind `appliance`, warranty until `2029-11-02` and confidence `0.9`, and another that answers warranty until `someday`
- **WHEN** a PDF is filed for each
- **THEN** the first answer SHALL be kept with that item, kind and date, and the second without a warranty date

### Requirement: ARC-033 Changes in the copy come back
Before each update of the copy (ARC-014), the instance SHALL list the place (STO-025), apply what changed there since the last update (ARC-034 to ARC-037), then write. A file autodo wrote whose bytes changed SHALL come in as a new paper there that supersedes the old one (ARC-024), and SHALL NOT be overwritten. It SHALL never change or remove a file it did not write, nor read or write the top `Inbox` folder (INB-003); an area named `Inbox` gets `Inbox (area)`.

#### Scenario: ARC-033.a A file put in an area folder is taken in
- **GIVEN** a copy in `/papers` and the synthetic PDF `Water bill.pdf` that a test put in `/papers/Household/Bills`
- **WHEN** the next update runs
- **THEN** `Household` SHALL hold a paper `Water bill` in `Bills`, made from an `inbox_file` item with origin `cloud folder`, no `scope.assign` call SHALL have been made, a folder answered by `document.extract_fields` SHALL be ignored, and `/papers/Household/Bills/Water bill.pdf` SHALL be unchanged

#### Scenario: ARC-033.b An area named Inbox
- **GIVEN** a document filed in an area named `Inbox`
- **WHEN** the copy is updated
- **THEN** it SHALL be written under `Inbox (area)/`, and nothing SHALL be written under `Inbox/`

#### Scenario: ARC-033.c An edited file supersedes the original
- **GIVEN** a copy in `/papers` holding `Household/Bills/Energy/Eneco November.pdf`
- **WHEN** a test writes other bytes to that file and the next update runs
- **THEN** a new paper SHALL sit in `Bills / Energy` with those bytes, linked `supersedes` the original, the file SHALL still hold the test's bytes, and the original SHALL no longer be in the copy

### Requirement: ARC-034 A file moved or renamed in the copy
A file autodo wrote that is found elsewhere in the copy, by the place's id for it or, without one, by the same size and sha256, SHALL move its paper to that folder of its area as a correction (ARC-008.c), its title taking the new file name without the extension. Missing folders SHALL be made, at most 3 deep (ARC-023); a deeper file goes in the third. Each change from the copy SHALL be an action of `job:paper-copy` with a reason naming the place.

#### Scenario: ARC-034.a A file moved in the copy
- **GIVEN** the paper `Eneco November` in `Household` under `Bills / Energy`, copied to `/papers`
- **WHEN** a test moves its file to `/papers/Household/Contracts/Energy/` and the next update runs
- **THEN** the paper SHALL sit in `Contracts / Energy`, its scope SHALL get an episode `corrected`, the action log SHALL hold an applied move by `job:paper-copy`, and no file SHALL be at its old place in `/papers`

#### Scenario: ARC-034.b A file renamed in the copy
- **GIVEN** the paper of ARC-034.a in a fake Google Drive's papers folder
- **WHEN** its file is renamed `Eneco 2026-11.pdf` there and the `paper-copy` job runs
- **THEN** the paper's title SHALL be `Eneco 2026-11`, and Google Drive SHALL have received no upload of it

### Requirement: ARC-035 A file removed from the copy
A file autodo wrote that is gone from the copy SHALL remove its paper through `archive.remove` (ARC-012). When that is refused, the file SHALL be written back and Today SHALL show one problem naming the paper and its keep-until date.

#### Scenario: ARC-035.a A file removed from the copy
- **GIVEN** a letter in `Household` copied to a fake Proton Drive CLI without node ids
- **WHEN** its file is deleted there and the `paper-copy` job runs
- **THEN** the letter SHALL no longer be listed, the action log SHALL hold an applied `archive.remove` by `job:paper-copy` that can be undone, and the CLI SHALL have been asked for no upload of it

#### Scenario: ARC-035.b A business record is kept
- **GIVEN** today is `2026-12-09`, an invoice dated `2026-12-01` copied to `/papers`
- **WHEN** a test deletes its file and the next update runs
- **THEN** the invoice SHALL still be listed, its file SHALL be in `/papers` again, and Today SHALL show one problem saying it is kept until `31 Dec 2033`

### Requirement: ARC-036 A new file in the copy
A file autodo did not write SHALL be taken in once as an `inbox_file` item (INB-001) and filed in the area and folder it sits in, whatever the model answers. At the top of the copy, outside every area's folder, it SHALL be placed and filed as from the Inbox folder (INB-004).

#### Scenario: ARC-036.a A new file at the top goes the Inbox way
- **GIVEN** a copy in `/papers`, the default scope `Household`, and a fake model that answers folder `Insurance`
- **WHEN** a test puts `policy.pdf` in `/papers` and the next update runs
- **THEN** a paper SHALL sit in `Household` under `Insurance`, and a second update SHALL take nothing more in

### Requirement: ARC-037 A top folder that is no area
A file under a top folder of the copy that is no area's SHALL make no area and rename none. A paper moved there SHALL stay where it was and be written back, a new file there SHALL be left alone, and Today SHALL show one problem naming the folder.

#### Scenario: ARC-037.a A top folder that is no area
- **GIVEN** the area `Household` only, and the paper `Eneco November` copied to `/papers`
- **WHEN** a test renames `/papers/Household` to `/papers/Home` and the next update runs
- **THEN** there SHALL be no area `Home`, `Household` SHALL keep its name and papers, the copy SHALL be under `/papers/Household` again, `/papers/Home` SHALL be left alone, and Today SHALL show one problem naming `Home`

### Requirement: ARC-038 When the app and the copy disagree
When a paper changed both in the app and in the copy since the last update, the app SHALL win: the change in the copy SHALL be dropped and the copy written as the app has it. An action of `job:paper-copy` SHALL be put back like any other (ACT-005), and the next update SHALL write the copy to match.

#### Scenario: ARC-038.a The app wins
- **GIVEN** the paper `Eneco November` in `Bills / Energy`, copied to `/papers`
- **WHEN** `alex` moves it to `Housing` in the app, a test moves its file to `/papers/Household/Contracts/`, and the next update runs
- **THEN** the paper SHALL sit in `Housing`, its file SHALL be at `/papers/Household/Housing/Eneco November.pdf`, and nothing SHALL be at `/papers/Household/Contracts/`

#### Scenario: ARC-038.b Putting a change back
- **GIVEN** the paper of ARC-034.a moved to `Contracts / Energy` by `job:paper-copy`
- **WHEN** `alex` presses `Put it back` on that action on the receipt, and the next update runs
- **THEN** the paper SHALL sit in `Bills / Energy` again, and its file SHALL be at `/papers/Household/Bills/Energy/Eneco November.pdf`

### Requirement: ARC-039 An unsure reading keeps its folder
When the answer of `document.extract_fields` is unsure or has a refused field, so that the document is filed without fields (ARC-003.b), the document SHALL still be filed in the folder the answer named, when that folder is valid (ARC-008). An answer that never came or has the wrong shape SHALL file it in `Unsorted`.

#### Scenario: ARC-039.a An unsure answer keeps its folder
- **GIVEN** `Household` with the folder `Receipts`, and fake models that answer folder `Receipts` with confidence `0.3`, or with an amount `12,3.4`
- **WHEN** a PDF is filed for each
- **THEN** both SHALL sit in `Receipts`, with type `other`, no extracted fields, and marked `needs review`

### Requirement: ARC-040 A paper's events, on the paper
The Papers API SHALL return with an opened paper the events that follow it up, and the opened paper SHALL show them after its todos as an opened mail does (MTR-043).

#### Scenario: ARC-040.a A paper's events come with it
- **GIVEN** the paper `De Regenboog, trip form` followed up by the planned event `Museum trip`, the proposed event `Christmas dinner at school` and a dismissed event
- **WHEN** a user opens it through the API
- **THEN** the answer SHALL hold `Museum trip` and then `Christmas dinner at school`, and SHALL NOT hold the dismissed event

### Requirement: ARC-041 Starter folders reuse names
`archive.taxonomy` (ARC-007) SHALL also receive the top-level folder names of the other scopes, at most 50, each once ignoring case, and be told to reuse one where it means the same. Folders that stand for a subject SHALL be left out.

#### Scenario: ARC-041.a Names of other areas are given
- **GIVEN** `Household` with the folders `Insurance`, `Insurance / Travel` and one for the subject `Family car`, and `Example BV` without folders
- **WHEN** a document is filed in `Example BV`
- **THEN** the input of `archive.taxonomy` SHALL hold `Insurance` as a folder name of another area, and neither `Travel` nor `Family car`

### Requirement: ARC-042 Empty folders are no tiles
A folder that holds no paper of any year in the areas in view, in it or below it, SHALL NOT be a tile (ARC-017). It SHALL stay a place to move a paper to (ARC-025).

#### Scenario: ARC-042.a An empty folder is no tile
- **GIVEN** `Household` with the folders `Bills`, holding one paper, and `Letters`, holding none
- **WHEN** the Papers API lists the folders, and then the places to move that paper to
- **THEN** the tiles SHALL hold `Bills` and not `Letters`, and the places SHALL hold `Letters`

#### Scenario: ARC-042.b A folder with papers of another year stays
- **GIVEN** the folder `Bills` with one paper of 2025 and none of 2026
- **WHEN** the Papers API lists the folders for 2026
- **THEN** there SHALL be a tile `Bills` with the count 0
