# documents/archive Specification

## Purpose

Documents filed from mail, per scope: the encrypted file (P13), its type and fields read by a model,
and contracts' end dates as deadlines. Amounts are exact minor units; filing moves no money (P3).

## Requirements

### Requirement: ARC-001 Documents
A document SHALL be an item of kind `document` in exactly one scope, with a title, a type (`invoice`, `receipt`, `contract`, `statement`, `policy`, `letter` or `other`), and optional date, counterparty, amount (integer minor units and an ISO 4217 currency) and end date. Its file SHALL be kept as an encrypted, content-addressed object (ING-009). An invoice SHALL be marked `finance candidate`.

#### Scenario: ARC-001.a A filed invoice
- **WHEN** a PDF invoice of `Example Plumbing` for `EUR 123.45` dated `2027-01-20` is filed in `Household`
- **THEN** the document SHALL hold type `invoice`, amount `12345` `EUR`, that counterparty and date, be marked `finance candidate`, and its file SHALL be an encrypted object

### Requirement: ARC-002 The archive.file tool
The `archive` module SHALL declare the tool `archive.file` with effect class `internal` and default level `act_with_undo`. It SHALL file one file of an item as a document with a link `filed_from` to that item, and SHALL file the same file of the same item at most once. Its inverse SHALL remove the document; the encrypted object SHALL stay (P13). The link type `filed_from` SHALL be declared from a document to any item.

#### Scenario: ARC-002.a Filing twice files once
- **GIVEN** a mail with one PDF attachment, filed once
- **WHEN** `archive.file` is requested again for the same attachment
- **THEN** there SHALL still be one document for it, with one `filed_from` link to the mail

#### Scenario: ARC-002.b Undo removes the document, not the file
- **WHEN** a user undoes the filing
- **THEN** the document SHALL no longer be listed, and the encrypted object SHALL still exist

### Requirement: ARC-003 The document.extract_fields workload
The `archive` module SHALL declare `document.extract_fields` (profile `identifiers_and_entities`, policy from the defaults, LLM-016) returning the type, title, date, counterparty, amount as a decimal text with a currency, and end date, with a confidence. The input SHALL be the source item's summary and the file's text, at most 4000 characters. Amounts SHALL be parsed without floats. It SHALL ship a synthetic eval set with at least 2 cases per type.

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

### Requirement: ARC-004 Contracts become a deadline and a todo
When a contract is filed with an end date, the `archive` module SHALL record the fact `contract.end_date` with that date in the document's scope, with the document as its source. The key SHALL be registered as a `date` with the label `Decide on renewal` and a deadline rule of 60 days (SBJ-002), so the contract is a deadline (TSK-001) that gets its todo when it comes up (TSK-003). The `archive` module SHALL NOT create a todo of its own.

#### Scenario: ARC-004.a A contract with an end date
- **GIVEN** today is `2027-01-15` and `todo.create` at `act_with_undo` in `Household`
- **WHEN** a contract `Energy contract` ending `2027-03-01` is filed in `Household`
- **THEN** `Household` SHALL hold the fact `contract.end_date` `2027-03-01` with the document as source, the deadlines page SHALL list it as `upcoming`, and exactly one todo `Decide on renewal: Energy contract` due `2027-03-01` SHALL follow up the fact and the document

### Requirement: ARC-005 The documents pages
A documents page SHALL list a scope's documents, newest first, filterable by type and by `finance candidate`. A document's page SHALL show its fields, `needs review`, the file to download, and the item it was filed from (LNK-004). A user SHALL be able to edit the fields; editing fields extracted by a workload SHALL record an episode `corrected`, feedback `disagree` on the call and a personal eval case (MSC-006, MSC-007).

#### Scenario: ARC-005.a Listing and filtering
- **GIVEN** an invoice, a contract and a letter in `Household`
- **WHEN** a user filters the documents page on `finance candidate`
- **THEN** only the invoice SHALL be listed

#### Scenario: ARC-005.b Correcting a field
- **GIVEN** an invoice whose amount was extracted as `12345` `EUR`
- **WHEN** `alex` sets the amount to `123.40`
- **THEN** it SHALL hold `12340` `EUR`, its scope SHALL get an episode `corrected`, the call SHALL record `disagree`, and a personal eval case SHALL hold the corrected fields
