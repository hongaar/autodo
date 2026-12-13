## MODIFIED Requirements

### Requirement: ARC-003 The document.extract_fields workload
The `archive` module SHALL declare `document.extract_fields` (LLM-001) returning type, title, date, counterparty, amount and currency, end date, folder (ARC-008) and superseded document (ARC-011), with a confidence. Its input SHALL be the source's summary, the file's text up to 4000 characters, and the scope's effective context. Amounts SHALL be parsed as money (LED-009). It SHALL ship a synthetic eval set with at least 2 cases per type.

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

### Requirement: ARC-005 Listing documents and correcting fields
The archive SHALL list a scope's documents by folder, newest first, filterable by type and by `finance candidate`. A user SHALL be able to correct a document's fields (ARC-021); editing fields extracted by a workload SHALL record an episode `corrected` and feedback `disagree` on the call (MSC-006).

#### Scenario: ARC-005.a Listing and filtering
- **GIVEN** an invoice, a contract and a letter in `Household`
- **WHEN** the archive lists `Household` filtered on `finance candidate`
- **THEN** only the invoice SHALL be listed

#### Scenario: ARC-005.b Correcting a field
- **GIVEN** an invoice whose amount was extracted as `12345` `EUR`
- **WHEN** `alex` sets the amount to `123.40`
- **THEN** it SHALL hold `12340` `EUR`, its scope SHALL get an episode `corrected`, and the call SHALL record `disagree`
