# documents/archive Specification

## Purpose

Documents filed from mail, per scope, in folders the users and the assistant shape (with subjects as folders):
the encrypted file and, for scans and photos, a local OCR copy; its type and fields read by a model; what it
supersedes; contracts' end dates as deadlines; and business records kept for seven years (P13). Amounts are exact
minor units; filing moves no money (P3).

## Requirements

### Requirement: ARC-001 Documents
A document SHALL be an item of kind `document` in exactly one scope, with a title, a type (`invoice`, `receipt`, `contract`, `statement`, `policy`, `letter` or `other`), and optional date, counterparty, amount (integer minor units and an ISO 4217 currency) and end date. Its file SHALL be kept as an encrypted, content-addressed object (ING-009). An invoice SHALL be marked `finance candidate`.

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
The `archive` module SHALL declare `document.extract_fields` (profile `identifiers_and_entities`, LLM-016) returning type, title, date, counterparty, amount and currency, end date, folder (ARC-008) and superseded document (ARC-011), with a confidence. Its input SHALL be the source's summary, the file's text up to 4000 characters, and the scope's effective context. Amounts SHALL be parsed as money (LED-009). It SHALL ship a synthetic eval set with at least 2 cases per type.

#### Scenario: ARC-003.a Fields from the answer
- **GIVEN** a fake model that answers type `invoice`, amount `123.45` `EUR` and confidence `0.9`
- **WHEN** a PDF is filed
- **THEN** the document SHALL hold amount `12345` `EUR`, and the model's input SHALL hold the PDF's text and no file bytes

#### Scenario: ARC-003.b An unsure answer files without fields
- **GIVEN** a fake model that answers with confidence `0.3`, or an amount `12,3.4`
- **WHEN** a PDF is filed
- **THEN** it SHALL be filed with type `other`, no extracted fields, and marked `needs review`

#### Scenario: ARC-003.c The eval set covers every type
- **WHEN** the evals of a model are run
- **THEN** the `document.extract_fields` eval set SHALL be run, with at least 2 synthetic cases of each type

#### Scenario: ARC-003.d Folder and supersedes are kept only if valid
- **GIVEN** a fake model that answers folder `A / B / C / D` and supersedes a document of another scope
- **WHEN** a PDF is filed
- **THEN** it SHALL be filed in `Unsorted` with no `supersedes` link, and its other fields SHALL be kept

#### Scenario: ARC-003.e Amounts use the currency's decimals
- **GIVEN** fake models that answer amount `1500` `JPY`, `12.345` `KWD`, `1.234` `EUR` and `10.00` `XYZ`
- **WHEN** a PDF is filed for each
- **THEN** the first two SHALL hold `1500` `JPY` and `12345` `KWD`, shown as `1500` and `12.345`, and the last two SHALL be filed with type `other`, no extracted fields, and marked `needs review`

### Requirement: ARC-004 Contracts become a deadline and a todo
When a contract is filed with an end date, the `archive` module SHALL record the fact `contract.end_date` with that date in the document's scope, with the document as its source. The key SHALL be registered as a `date` with the label `Decide on renewal` and a deadline rule of 60 days (SBJ-002), so the contract is a deadline (TSK-001) that gets its todo when it comes up (TSK-003). The `archive` module SHALL NOT create a todo of its own.

#### Scenario: ARC-004.a A contract with an end date
- **GIVEN** today is `2027-01-15` and `todo.create` at `act_with_undo` in `Household`
- **WHEN** a contract `Energy contract` ending `2027-03-01` is filed in `Household`
- **THEN** `Household` SHALL hold the fact `contract.end_date` `2027-03-01` with the document as source, the deadlines page SHALL list it as `upcoming`, and exactly one todo `Decide on renewal: Energy contract` due `2027-03-01` SHALL follow up the fact and the document

### Requirement: ARC-005 The documents pages
A documents page SHALL list a scope's documents by folder, newest first, filterable by type and by `finance candidate`. A document's page SHALL show its fields, folder, `needs review`, the files to download, and the item it was filed from (LNK-004). A user SHALL be able to edit the fields; editing fields extracted by a workload SHALL record an episode `corrected`, feedback `disagree` on the call and a personal eval case (MSC-006, MSC-007).

#### Scenario: ARC-005.a Listing and filtering
- **GIVEN** an invoice, a contract and a letter in `Household`
- **WHEN** a user filters the documents page on `finance candidate`
- **THEN** only the invoice SHALL be listed

#### Scenario: ARC-005.b Correcting a field
- **GIVEN** an invoice whose amount was extracted as `12345` `EUR`
- **WHEN** `alex` sets the amount to `123.40`
- **THEN** it SHALL hold `12340` `EUR`, its scope SHALL get an episode `corrected`, the call SHALL record `disagree`, and a personal eval case SHALL hold the corrected fields

### Requirement: ARC-006 Folders
Each scope SHALL have a tree of folders, at most 3 deep, with names of 1 to 80 characters unique among siblings ignoring case. Every document SHALL sit in one folder of its own scope, or in the scope's root, shown as `Unsorted`. Users SHALL be able to create, rename, move and remove folders on the documents page. A folder that holds documents or folders SHALL NOT be removed.

#### Scenario: ARC-006.a Users manage folders
- **WHEN** `alex` creates the folder `Insurance` in `Household`, then `Car` inside it, and renames `Car` to `Vehicles`
- **THEN** the documents page of `Household` SHALL show `Insurance / Vehicles`, and the audit log SHALL record each change by `alex`

#### Scenario: ARC-006.b A folder that holds anything is not removed
- **GIVEN** the folder `Insurance` holding one document
- **WHEN** `alex` removes `Insurance`
- **THEN** the page SHALL say it holds 1 document, and `Insurance` SHALL remain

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
- **THEN** the documents page SHALL show the folder as `Blue car`

### Requirement: ARC-010 Local OCR
A PDF without a text layer, and a JPEG or PNG, SHALL be read by the local OCR engine (Tesseract `nld` and `eng`, at most 20 pages, at most 120 seconds) before extraction, with no network access. The OCRed PDF SHALL be kept as a second encrypted object, offered for download next to the original, which SHALL stay unchanged (P4). When OCR fails, the file SHALL be filed without text.

#### Scenario: ARC-010.a A scanned PDF is read by OCR
- **GIVEN** an image-only PDF of a synthetic Dutch letter
- **WHEN** it is filed
- **THEN** the model's input SHALL hold the letter's text, the document SHALL offer the original and the OCRed PDF, and the original object SHALL hold the bytes that were filed

#### Scenario: ARC-010.b A photo is read by OCR
- **GIVEN** a PNG of a synthetic receipt
- **WHEN** it is filed
- **THEN** the model's input SHALL hold the receipt's text

#### Scenario: ARC-010.c OCR failure files without text
- **GIVEN** an OCR engine that fails
- **WHEN** an image-only PDF is filed
- **THEN** it SHALL be filed without text and without an OCRed object

### Requirement: ARC-011 Supersedes
`document.extract_fields` SHALL see the title, type and date of the 10 newest documents of the scope with the same counterparty, and MAY answer which one the new document supersedes. `archive.file` SHALL then link the new one `supersedes` the old one. When both are contracts, the old `contract.end_date` fact SHALL be replaced by the new one (TSK-005). A superseded document SHALL name its successor and be hidden from the documents page unless asked. A user SHALL be able to set or clear the link.

#### Scenario: ARC-011.a A renewed contract supersedes the old one
- **GIVEN** the contract `Energy contract 2026` with an open todo `Decide on renewal: Energy contract 2026`, and a fake model that answers it is superseded
- **WHEN** the contract `Energy contract 2027` of the same counterparty is filed
- **THEN** it SHALL be linked `supersedes` the old one, the old one's page SHALL name its successor, and the old renewal todo SHALL be done

#### Scenario: ARC-011.c Superseded documents are hidden
- **GIVEN** a contract superseded by a newer one
- **WHEN** a user opens the documents page, and then asks to show superseded documents
- **THEN** the old contract SHALL first be hidden and then listed as superseded

#### Scenario: ARC-011.b A user clears a supersedes link
- **GIVEN** a document that supersedes another
- **WHEN** `alex` clears the link
- **THEN** neither document SHALL name the other, and the older one SHALL be listed again by default

### Requirement: ARC-012 Retention of business records
Invoices, receipts and statements SHALL be business records, kept until 31 December of the seventh year after their date, or after the filing date when they have none (P13). The keep-until date SHALL show on the document. The tool `archive.remove` (effect `internal`, default `act_with_undo`) SHALL remove a document and be undoable; it SHALL refuse a business record before its keep-until date. No document's file object SHALL be deleted.

#### Scenario: ARC-012.a Keep-until of a business record
- **WHEN** an invoice dated `2027-01-20` is filed
- **THEN** its page SHALL show it is kept until `2034-12-31`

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
