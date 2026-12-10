## RENAMED Requirements
- FROM: `### Requirement: ARC-005 The documents pages`
- TO: `### Requirement: ARC-005 Listing documents and correcting fields`

## MODIFIED Requirements

### Requirement: ARC-004 Contracts become a deadline and a todo
When a contract is filed with an end date, the `archive` module SHALL record the fact `contract.end_date` with that date in the document's scope, with the document as its source. The key SHALL be registered as a `date` with the label `Decide on renewal` and a deadline rule of 60 days (SBJ-002), so the contract is a deadline (TSK-001) that gets its todo when it comes up (TSK-003). The `archive` module SHALL NOT create a todo of its own.

#### Scenario: ARC-004.a A contract with an end date
- **GIVEN** today is `2027-01-15` and `todo.create` at `act_with_undo` in `Household`
- **WHEN** a contract `Energy contract` ending `2027-03-01` is filed in `Household`
- **THEN** `Household` SHALL hold the fact `contract.end_date` `2027-03-01` with the document as source, the deadline SHALL be `upcoming`, and exactly one todo `Decide on renewal: Energy contract` due `2027-03-01` SHALL follow up the fact and the document

### Requirement: ARC-005 Listing documents and correcting fields
The archive SHALL list a scope's documents by folder, newest first, filterable by type and by `finance candidate`. A user SHALL be able to correct a document's fields (ARC-021); editing fields extracted by a workload SHALL record an episode `corrected`, feedback `disagree` on the call and a personal eval case (MSC-006, MSC-007).

#### Scenario: ARC-005.a Listing and filtering
- **GIVEN** an invoice, a contract and a letter in `Household`
- **WHEN** the archive lists `Household` filtered on `finance candidate`
- **THEN** only the invoice SHALL be listed

#### Scenario: ARC-005.b Correcting a field
- **GIVEN** an invoice whose amount was extracted as `12345` `EUR`
- **WHEN** `alex` sets the amount to `123.40`
- **THEN** it SHALL hold `12340` `EUR`, its scope SHALL get an episode `corrected`, the call SHALL record `disagree`, and a personal eval case SHALL hold the corrected fields

### Requirement: ARC-006 Folders
Each scope SHALL have a tree of folders, at most 3 deep, with names of 1 to 80 characters unique among siblings ignoring case. Every document SHALL sit in one folder of its own scope, or in the scope's root, shown as `Unsorted`. The archive SHALL let users create, rename, move and remove folders. A folder that holds documents or folders SHALL NOT be removed.

#### Scenario: ARC-006.a Users manage folders
- **WHEN** `alex` creates the folder `Insurance` in `Household`, then `Car` inside it, and renames `Car` to `Vehicles`
- **THEN** the folders of `Household` SHALL be `Insurance / Vehicles`, and the audit log SHALL record each change by `alex`

#### Scenario: ARC-006.b A folder that holds anything is not removed
- **GIVEN** the folder `Insurance` holding one document
- **WHEN** `alex` removes `Insurance`
- **THEN** it SHALL be refused saying it holds 1 document, and `Insurance` SHALL remain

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

### Requirement: ARC-011 Supersedes
`document.extract_fields` SHALL see the title, type and date of the 10 newest documents of the scope with the same counterparty, and MAY answer which one the new document supersedes. `archive.file` SHALL then link the new one `supersedes` the old one. When both are contracts, the old `contract.end_date` fact SHALL be replaced by the new one (TSK-005). A superseded document SHALL name its successor and be left out of the archive's lists unless asked. A user SHALL be able to set or clear the link.

#### Scenario: ARC-011.a A renewed contract supersedes the old one
- **GIVEN** the contract `Energy contract 2026` with an open todo `Decide on renewal: Energy contract 2026`, and a fake model that answers it is superseded
- **WHEN** the contract `Energy contract 2027` of the same counterparty is filed
- **THEN** it SHALL be linked `supersedes` the old one, the old one SHALL name its successor, and the old renewal todo SHALL be done

#### Scenario: ARC-011.c Superseded documents are hidden
- **GIVEN** a contract superseded by a newer one
- **WHEN** the archive lists the documents, and then lists them with superseded documents
- **THEN** the old contract SHALL first be hidden and then listed as superseded

#### Scenario: ARC-011.b A user clears a supersedes link
- **GIVEN** a document that supersedes another
- **WHEN** `alex` clears the link
- **THEN** neither document SHALL name the other, and the older one SHALL be listed again by default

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

### Requirement: ARC-022 The Papers screen
The app SHALL have a Papers place: `Add a paper` with its result right under it, the folders as tiles with counts, the year switch, and Just in. A folder SHALL show its subfolders as outlined tiles, its papers, the year switch, and a way back that names its parent. Its find field SHALL search in papers (SRH-014).

#### Scenario: ARC-022.a Into a folder and back
- **GIVEN** the synthetic world
- **WHEN** a user opens Papers, presses the tile `Bills`, then `Energy`, opens a paper, closes it and goes back
- **THEN** `Energy` SHALL show its papers and a way back named `Bills`, the paper SHALL open in place, and going back SHALL show `Bills` with its subfolders

