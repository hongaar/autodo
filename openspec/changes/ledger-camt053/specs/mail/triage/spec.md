## ADDED Requirements

### Requirement: MTR-014 Statements from mail
When a mail is filed (MTR-011), each attachment that the CAMT.053 source reads as a statement (SCM-001) SHALL be requested as `ledger.import_statement` (LED-014) in the mail's scope. Attachments that it does not read SHALL be left to MTR-011 alone. `noise` mail and mail only placed (MTR-005) SHALL not be imported from.

#### Scenario: MTR-014.a A statement attached to mail is imported
- **GIVEN** a mail `Your statement` in `Household`, triaged `fyi`, with a CAMT.053 attachment of 2 entries for an unknown account and a second XML attachment that is not a statement
- **WHEN** `mail-sweep` runs
- **THEN** the account SHALL be created in `Household` with 2 transactions, and the other XML attachment SHALL not be imported

#### Scenario: MTR-014.b Noise is not imported
- **GIVEN** a mail with a CAMT.053 attachment, triaged `noise`
- **WHEN** `mail-sweep` runs
- **THEN** no transaction SHALL be imported
