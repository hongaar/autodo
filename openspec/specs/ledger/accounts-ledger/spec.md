# ledger/accounts-ledger Specification

## Purpose

Bank accounts per scope (constitution P11) and their transactions, imported from statement files: amounts
in integer minor units with an ISO 4217 currency (P10), never duplicated on re-import and each traceable to
its file (P4), with statements that must add up. Every import, by upload or from mail, runs through one tool
that can be undone; the files themselves are kept (P13). The ledger moves no money (P3).

## Requirements

### Requirement: LED-008 Bank accounts belong to a scope
A bank account SHALL be identified by its IBAN and currency, and SHALL belong to exactly one scope (P11). The `ledger` module SHALL be declared. The first import of a statement for an account that is not yet known SHALL place the account in the scope the user chose for that import. Every later import for that account SHALL use the account's scope, whatever scope is chosen. Every transaction SHALL be an item of kind `transaction` in its account's scope.

#### Scenario: LED-008.a The first import of an account places it in the chosen scope
- **GIVEN** no account for `NL91ABNA0417164300` `EUR`
- **WHEN** `alex` imports a statement for that account and chooses the scope `Example BV`
- **THEN** the account SHALL belong to `Example BV`, and each imported transaction SHALL be an item of kind `transaction` in `Example BV`

#### Scenario: LED-008.b Later imports follow the account's scope
- **GIVEN** the account `NL91ABNA0417164300` `EUR` in `Example BV`
- **WHEN** a later statement for it is imported with the scope `Household` chosen
- **THEN** its new transactions SHALL be in `Example BV`, and the import result SHALL say they went to `Example BV`

### Requirement: LED-009 Amounts in integer minor units
A transaction's amount SHALL be stored as a signed integer number of minor units with an ISO 4217 currency code: positive for a credit, negative for a debit (P10). Amounts SHALL be read from decimal text without floats, using the number of decimals of the currency (two for `EUR`, zero for `JPY`, three for `KWD`). An amount with more decimals than its currency allows, or with a currency code that is not in ISO 4217, SHALL be refused.

#### Scenario: LED-009.a Debits and credits in minor units
- **WHEN** a statement holds a debit of `123.45` `EUR` and a credit of `0.10` `EUR`
- **THEN** the transactions SHALL hold `-12345` and `10`, both `EUR`

#### Scenario: LED-009.b Decimals follow the currency
- **WHEN** amounts `1500` `JPY`, `1.234` `KWD` and `1.234` `EUR` are read
- **THEN** the first two SHALL become `1500` and `1234` minor units, and `1.234` `EUR` SHALL be refused as having too many decimals

#### Scenario: LED-009.c Decimal text and minor units round-trip
- **WHEN** any integer number of minor units in any supported currency is written as decimal text and read back (property-based)
- **THEN** the result SHALL equal the original number, and no float SHALL be involved

### Requirement: LED-010 Idempotent import
Importing a statement file SHALL store the file as a raw object (ING-009) and record an import batch with its source, adapter version, user and instance. An entry SHALL be identified by the bank's entry reference when given, else by a deterministic fingerprint that counts identical entries on one day in one file apart. An entry already in the ledger SHALL NOT be added again (P4). The import result SHALL count the new and the already known transactions.

#### Scenario: LED-010.a The same file twice
- **GIVEN** a statement file with 5 entries, imported once
- **WHEN** the same file is imported again
- **THEN** the result SHALL say 0 new and 5 already known, the account SHALL still have 5 transactions, and the store SHALL hold one raw object for the file

#### Scenario: LED-010.b Overlapping statements
- **GIVEN** a statement for January 1 to 31 with 5 entries, imported
- **WHEN** a statement for January 15 to February 15 is imported that repeats 2 of those entries and adds 3 others
- **THEN** the result SHALL say 3 new and 2 already known, and the account SHALL have 8 transactions

#### Scenario: LED-010.c Two identical payments on one day
- **GIVEN** a statement without entry references that holds two debits of `4.50` `EUR` to the same counterparty with the same description on the same day
- **WHEN** it is imported, and then imported again
- **THEN** the account SHALL have 2 such transactions after both imports

### Requirement: LED-011 Every transaction traces back to its file
Each transaction SHALL keep its statement, the position of its entry in the file, its import batch, the adapter and its version, and the raw object of the file (P4). A transaction's page SHALL show these, and SHALL offer the original file for download.

#### Scenario: LED-011.a From a transaction to its file
- **GIVEN** a transaction imported from the third entry of `statement-2027-01.xml` by `alex`
- **WHEN** a user opens the transaction
- **THEN** the page SHALL show the file name, the statement id, entry position 3, the import time, `alex`, the adapter name and version, and downloading the file SHALL return exactly the uploaded bytes

### Requirement: LED-012 Statement balances must add up
For each statement the opening booked balance plus the sum of its booked entries SHALL equal the closing booked balance, in minor units. A file with a statement that does not add up SHALL be refused as a whole, naming the statement and the difference, and nothing from it SHALL be added to the ledger. The closing balance of the latest statement SHALL be the account's balance, with its date.

#### Scenario: LED-012.a Balances that add up
- **GIVEN** a statement with opening balance `1000.00` `EUR`, entries `-123.45` and `50.00`, and closing balance `926.55` `EUR`
- **WHEN** it is imported
- **THEN** the import SHALL succeed and the account SHALL show balance `926.55` `EUR` on the statement's closing date

#### Scenario: LED-012.b Balances that don't add up
- **GIVEN** the same statement with closing balance `926.50` `EUR`
- **WHEN** it is imported
- **THEN** the import SHALL be refused with a message naming the statement and a difference of `0.05` `EUR`, and no account, transaction or import batch SHALL be added

### Requirement: LED-013 The ledger pages
The ledger pages SHALL offer an upload form for a statement file with a scope to choose, a list of accounts grouped by scope with each account's balance and its date, and per account a list of its transactions, newest first, with date, counterparty, description and amount. The transactions SHALL be filterable by a date range and by text in the counterparty or description. Each import SHALL be recorded in the audit log.

#### Scenario: LED-013.a Uploading a statement file
- **WHEN** `alex` uploads a statement file with 4 new entries and chooses `Example BV`
- **THEN** the page SHALL show 4 new and 0 already known for that account, and the audit log SHALL record the import by `alex`

#### Scenario: LED-013.b Accounts per scope
- **GIVEN** the account `NL91ABNA0417164300` in `Example BV` and `NL02ABNA0123456789` in `Household`
- **WHEN** a user opens the ledger
- **THEN** each account SHALL be listed under its scope with its balance and the balance's date

#### Scenario: LED-013.c An account's transactions
- **GIVEN** an account with transactions from `Example Plumbing` in January and `Example Grocer` in February
- **WHEN** a user filters its transactions on January, or on the text `plumb`
- **THEN** only the transactions from `Example Plumbing` SHALL be listed

### Requirement: LED-014 The ledger.import_statement tool
The `ledger` module SHALL declare the tool `ledger.import_statement` with effect class `internal` and default level `act_with_undo`, and every import SHALL run through it: an upload as an action of the user, a mail attachment (MTR-014) as an action of the assistant, shown on the mail and keeping the mail as its source. Its inverse SHALL remove the transactions the import added, and the account if the import created it; the raw file SHALL stay (P13).

#### Scenario: LED-014.a Undoing an import
- **GIVEN** a statement file with 3 new entries imported by `ledger.import_statement`, for an account that existed before
- **WHEN** a user undoes the action, and then imports the file again
- **THEN** after the undo the account SHALL have none of those 3 transactions and the raw object SHALL still exist, and after the new import it SHALL have all 3

#### Scenario: LED-014.b A statement from mail traces back to the mail
- **GIVEN** a statement imported from an attachment of the mail `Your statement` in `Household`
- **WHEN** a user opens one of its transactions
- **THEN** the page SHALL name the mail and link to it, and the action log SHALL hold the import as an action of the assistant

### Requirement: LED-015 Statement files in every supported format
The ledger SHALL take statement files in each format a statement source reads (CAMT.053, SCM-001; MT940, SMT-001), by upload and from mail alike. It SHALL recognise a file's format by its content, not by its name or type, and read it with that format's source. The import batch and each transaction's trace SHALL name that source and its version (LED-010, LED-011). A file in no supported format SHALL be refused with a reason that names the supported formats, and nothing from it SHALL be added.

#### Scenario: LED-015.a An MT940 file is read by the MT940 source
- **WHEN** `alex` uploads an MT940 statement named `statement.txt` with 2 entries for an unknown account and chooses `Example BV`
- **THEN** the account SHALL be created in `Example BV` with 2 transactions, and a transaction's page SHALL name the adapter `mt940` and its version

#### Scenario: LED-015.b A file in no supported format
- **WHEN** a user uploads a plain text file that is neither CAMT.053 nor MT940
- **THEN** the upload SHALL be refused with a reason naming CAMT.053 and MT940, and the ledger SHALL be unchanged
