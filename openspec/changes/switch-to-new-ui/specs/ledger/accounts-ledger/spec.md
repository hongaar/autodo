## MODIFIED Requirements

### Requirement: LED-011 Every transaction traces back to its file
Each transaction SHALL keep its statement, the position of its entry in the file, its import batch, the adapter and its version, and the raw object of the file (P4). A transaction's trace SHALL return these, and the original file.

#### Scenario: LED-011.a From a transaction to its file
- **GIVEN** a transaction imported from the third entry of `statement-2027-01.xml` by `alex`
- **WHEN** the transaction's trace is read
- **THEN** it SHALL hold the file name, the statement id, entry position 3, the import time, `alex`, the adapter name and version, and the file SHALL read back as exactly the uploaded bytes

### Requirement: LED-014 The ledger.import_statement tool
The `ledger` module SHALL declare the tool `ledger.import_statement` with effect class `internal` and default level `act_with_undo`, and every import SHALL run through it: an upload as an action of the user, a mail attachment (MTR-014) as an action of the assistant, shown on the mail and keeping the mail as its source. Its inverse SHALL remove the transactions the import added, and the account if the import created it; the raw file SHALL stay (P13).

#### Scenario: LED-014.a Undoing an import
- **GIVEN** a statement file with 3 new entries imported by `ledger.import_statement`, for an account that existed before
- **WHEN** a user undoes the action, and then imports the file again
- **THEN** after the undo the account SHALL have none of those 3 transactions and the raw object SHALL still exist, and after the new import it SHALL have all 3

#### Scenario: LED-014.b A statement from mail traces back to the mail
- **GIVEN** a statement imported from an attachment of the mail `Your statement` in `Household`
- **WHEN** one of its transactions' trace is read
- **THEN** its trace SHALL name the mail, and the action log SHALL hold the import as an action of the assistant

### Requirement: LED-015 Statement files in every supported format
The ledger SHALL take statement files in each format a statement source reads (CAMT.053, SCM-001; MT940, SMT-001), by the file inbox and by mail. It SHALL recognise a file's format by its content, not its name, and read it with that format's source. The import batch and each transaction's trace SHALL name that source and its version (LED-010, LED-011). A file in no supported format SHALL be refused with a reason that names the supported formats, and nothing from it SHALL be added.

#### Scenario: LED-015.a An MT940 file is read by the MT940 source
- **WHEN** `alex` adds an MT940 statement named `statement.txt` with 2 entries for an unknown account in `Example BV`
- **THEN** the account SHALL be created in `Example BV` with 2 transactions, and a transaction's trace SHALL name the adapter `mt940` and its version

#### Scenario: LED-015.b A file in no supported format
- **WHEN** a user imports a plain text file that is neither CAMT.053 nor MT940
- **THEN** the import SHALL be refused with a reason naming CAMT.053 and MT940, and the ledger SHALL be unchanged

### Requirement: LED-022 The Money screen
The app SHALL have a Money place: the figures as sentences, each with one highlighted figure and `How so?` that unfolds what is behind it; the accounts, where pressing one narrows the payments; and `In and out`. An opened payment SHALL show its amount, state, what the bank says and where it was put. There SHALL be no chart.

#### Scenario: LED-022.a How so, and one account
- **GIVEN** the synthetic world
- **WHEN** a user opens Money, presses `How so?` on what is left to pay, presses the business account, and opens a payment
- **THEN** the bills behind the figure SHALL unfold, only the business account's payments SHALL be listed, and the payment SHALL open in place with its state

## REMOVED Requirements

### Requirement: LED-013 The ledger pages
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Statements come in through the file inbox (INB-005) or mail (MTR-014); accounts and their payments are on Money (LED-017, LED-019, LED-020).

