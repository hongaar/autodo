## MODIFIED Requirements

### Requirement: ARC-003 The document.extract_fields workload
The `archive` module SHALL declare `document.extract_fields` (profile `identifiers_and_entities`, LLM-016) returning type, title, date, counterparty, amount as decimal text with a currency, end date, folder (ARC-008) and superseded document (ARC-011), with a confidence. Its input SHALL be the source's summary, the file's text up to 4000 characters, and the scope's effective context. Amounts SHALL be parsed without floats. It SHALL ship a synthetic eval set with at least 2 cases per type.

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

## ADDED Requirements

### Requirement: ARC-013 VAT lines in the extraction
For an invoice or receipt, `document.extract_fields` SHALL also return its direction, `sales` or `purchase` as seen from the scope, and its VAT lines (VAT-003), with amounts as decimal text parsed without floats. The archive SHALL keep them with the document's extracted fields. Its eval set SHALL hold at least 2 synthetic cases of each VAT kind, for sales and for purchases.

#### Scenario: ARC-013.a Direction and VAT lines from the answer
- **GIVEN** a fake model that answers type `invoice`, amount `121.00` `EUR`, direction `sales`, one line `21%` `domestic` with net `100.00` and VAT `21.00`, and confidence `0.9`
- **WHEN** a PDF is filed in `Example BV`
- **THEN** the extraction kept with the document SHALL hold direction `sales` and that line in minor units, and the model's input SHALL hold the charter of `Example BV`

#### Scenario: ARC-013.b The eval set covers every VAT kind
- **WHEN** the evals of a model are run
- **THEN** the `document.extract_fields` eval set SHALL hold at least 2 synthetic cases of each VAT kind for sales and for purchases
