## MODIFIED Requirements

### Requirement: ARC-001 Documents
A document SHALL be an item of kind `document` in exactly one scope, with a title, a type (`invoice`, `receipt`, `contract`, `statement`, `policy`, `letter`, `manual` or `other`), and optional date, counterparty, amount (integer minor units and an ISO 4217 currency) and end date. Its file SHALL be kept as an encrypted, content-addressed object (ING-009). An invoice SHALL be marked `finance candidate`.

#### Scenario: ARC-001.a A filed invoice
- **WHEN** a PDF invoice of `Example Plumbing` for `EUR 123.45` dated `2027-01-20` is filed in `Household`
- **THEN** the document SHALL hold type `invoice`, amount `12345` `EUR`, that counterparty and date, be marked `finance candidate`, and its file SHALL be an encrypted object

## ADDED Requirements

### Requirement: ARC-032 The thing a paper is about
For an invoice, a receipt or a manual, `document.extract_fields` (ARC-003) SHALL also return the thing it is about when that is a durable good, as a short name and a kind, and for an invoice or receipt the date its warranty ends when the paper states one. A date that does not parse SHALL be left out; the other fields SHALL be kept.

#### Scenario: ARC-032.a The thing bought and its warranty
- **GIVEN** a fake model that answers type `receipt`, item `Bosch dishwasher` of kind `appliance`, warranty until `2029-11-02` and confidence `0.9`, and another that answers warranty until `someday`
- **WHEN** a PDF is filed for each
- **THEN** the first answer SHALL be kept with that item, kind and date, and the second without a warranty date
