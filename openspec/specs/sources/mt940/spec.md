# sources/mt940 Specification

## Purpose

The MT940 statement-file source (SWIFT customer statements, as most Dutch banks export them): reads accounts,
balances and booked entries with their details, refuses incomplete files and accounts that are not an IBAN, and
has no network access (P1, P6).

## Requirements

### Requirement: SMT-001 Reading MT940 statement files
The MT940 source SHALL read MT940 customer statement files. For each statement it SHALL return the account's IBAN, currency, statement number, period, opening and closing booked balances, and each entry with its booking date (the entry date, else the value date), value date, signed amount in minor units (LED-009), counterparty, counterparty IBAN and description. Header and trailer lines SHALL be ignored, and a file that is not UTF-8 SHALL be read as Latin-1. It SHALL have no network access.

#### Scenario: SMT-001.a An ING-style statement with structured details
- **GIVEN** a synthetic MT940 statement for `NL91ABNA0417164300` `EUR`, opening balance `1000,00`, a debit of `123,45` whose details name `/NAME/Example Plumbing/` with an IBAN and `/REMI/Invoice 2027-001/`, a credit of `50,00`, and closing balance `926,55`
- **WHEN** the source reads it
- **THEN** it SHALL return one statement with that IBAN, currency, statement number, period and both balances, and two entries: `-12345` to `Example Plumbing` with that IBAN and description `Invoice 2027-001`, and `5000`

#### Scenario: SMT-001.b Free-text details and an entry without a booking date
- **GIVEN** an MT940 statement whose entry has details in free text over three lines, and no entry date in its `:61:` field
- **WHEN** the source reads it
- **THEN** the entry's description SHALL be the text with its line breaks and repeated spaces collapsed, and its booking date SHALL be its value date

#### Scenario: SMT-001.c Several statements in one file, with header lines
- **GIVEN** an MT940 file that starts with bank header lines and holds statements for two accounts, each ending in a trailer line
- **WHEN** it is imported
- **THEN** both accounts SHALL get their transactions, and the import result SHALL count new and already known transactions per account

#### Scenario: SMT-001.d A Latin-1 file
- **GIVEN** an MT940 file encoded as Latin-1 with the counterparty `Café Example`
- **WHEN** the source reads it
- **THEN** the counterparty SHALL be `Café Example`

### Requirement: SMT-002 Malformed MT940 files are refused
An MT940 file that misses a field the ledger needs (account, opening or closing balance, an entry's date, direction or amount), or that holds a date, amount or currency that cannot be read, SHALL be refused with a reason that names what is wrong, and nothing from it SHALL be added to the ledger. A file whose account is not given as an IBAN SHALL be refused, because the ledger identifies accounts by IBAN (LED-008).

#### Scenario: SMT-002.a Files that are not complete MT940 statements
- **WHEN** a user uploads an MT940 file without a closing balance, and one with an entry without an amount
- **THEN** each upload SHALL be refused with a reason naming the missing field, and the ledger SHALL be unchanged

#### Scenario: SMT-002.b An account that is not an IBAN
- **WHEN** a user uploads an MT940 file whose account field holds only a bank account number
- **THEN** the upload SHALL be refused with a reason saying the account is not an IBAN, and the ledger SHALL be unchanged
