## MODIFIED Requirements

### Requirement: MTR-011 Filing mail
After a mail is categorised `fyi`, `action` or `document`, each PDF, JPEG or PNG attachment of it SHALL be requested as `archive.file` (ARC-002), read by OCR when it has no text (ARC-010), and a `document` mail without one SHALL have its text filed instead. Other attachments of a `document` mail SHALL be filed without text. `noise` mail and mail only placed (MTR-005) SHALL not be filed. A waiting extraction SHALL be tried again on a later run.

#### Scenario: MTR-011.a A document mail with an invoice
- **GIVEN** a mail `Your invoice` with a PDF attachment, triaged `document`, and `archive.file` at `act_with_undo`
- **WHEN** `mail-sweep` runs
- **THEN** one document SHALL be filed from the attachment, with a `filed_from` link to the mail

#### Scenario: MTR-011.b Noise is not filed
- **GIVEN** a mail with a PDF attachment, triaged `noise`
- **WHEN** `mail-sweep` runs
- **THEN** no document SHALL be filed

#### Scenario: MTR-011.c An image attachment is filed with its OCR text
- **GIVEN** a mail triaged `fyi` with a PNG of a synthetic receipt
- **WHEN** `mail-sweep` runs
- **THEN** one document SHALL be filed from the PNG, and the model's input SHALL hold the receipt's text
