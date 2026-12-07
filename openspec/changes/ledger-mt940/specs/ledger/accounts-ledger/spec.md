## ADDED Requirements

### Requirement: LED-015 Statement files in every supported format
The ledger SHALL take statement files in each format a statement source reads (CAMT.053, SCM-001; MT940, SMT-001), by upload and from mail alike. It SHALL recognise a file's format by its content, not by its name or type, and read it with that format's source. The import batch and each transaction's trace SHALL name that source and its version (LED-010, LED-011). A file in no supported format SHALL be refused with a reason that names the supported formats, and nothing from it SHALL be added.

#### Scenario: LED-015.a An MT940 file is read by the MT940 source
- **WHEN** `alex` uploads an MT940 statement named `statement.txt` with 2 entries for an unknown account and chooses `Example BV`
- **THEN** the account SHALL be created in `Example BV` with 2 transactions, and a transaction's page SHALL name the adapter `mt940` and its version

#### Scenario: LED-015.b A file in no supported format
- **WHEN** a user uploads a plain text file that is neither CAMT.053 nor MT940
- **THEN** the upload SHALL be refused with a reason naming CAMT.053 and MT940, and the ledger SHALL be unchanged
