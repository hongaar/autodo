# sources/camt053 Specification

## Purpose

The CAMT.053 statement-file source (ISO 20022 `camt.053.001.02` and later): reads accounts, balances and booked
entries from any bank's export, refuses malformed and unsafe XML, and has no network access (P1, P6).

## Requirements

### Requirement: SCM-001 Reading CAMT.053 statement files
The CAMT.053 source SHALL read `camt.053.001.02` and later files. For each statement in a file it SHALL return the account's IBAN and currency, the statement id and period, the opening and closing booked balances, and each booked entry with its dates, amount, direction, counterparty, description and the bank's entry reference where given. Entries that are not booked SHALL be left out. It SHALL declare its name and version, with no network access or external effects.

#### Scenario: SCM-001.a A synthetic ABN AMRO statement
- **GIVEN** a synthetic statement in ABN AMRO's CAMT.053 layout for `NL91ABNA0417164300` `EUR` with a debit of `123.45` to `Example Plumbing` with description `Invoice 2027-001` and a credit of `50.00`
- **WHEN** the source reads it
- **THEN** it SHALL return one statement with that IBAN, currency, statement id, period and both booked balances, and the two entries with their dates, amounts, directions, counterparty and description

#### Scenario: SCM-001.b Pending entries are left out
- **GIVEN** a statement with two booked entries and one pending entry
- **WHEN** the source reads it
- **THEN** it SHALL return only the two booked entries

#### Scenario: SCM-001.c Several statements in one file
- **GIVEN** a file with statements for two accounts
- **WHEN** it is imported
- **THEN** both accounts SHALL get their transactions, and the import result SHALL count new and already known transactions per account

### Requirement: SCM-002 Malformed and unsafe files are refused
A file that is not well-formed XML, is not a CAMT.053 document, or misses an element the ledger needs (account, balances, amount, currency, credit or debit, booking date) SHALL be refused with a reason that names what is wrong, and nothing from it SHALL be added to the ledger. The source SHALL NOT resolve external entities, load DTDs or reach the network while reading, and a file that declares a DTD SHALL be refused.

#### Scenario: SCM-002.a A file that is not a CAMT.053 statement
- **WHEN** a user uploads a PDF, an XML file of another message type, or a CAMT.053 file with an entry without an amount
- **THEN** each upload SHALL be refused with a reason, and the ledger SHALL be unchanged

#### Scenario: SCM-002.b Unsafe XML is refused
- **WHEN** a CAMT.053 file declares a DTD with an external entity or a nested entity expansion
- **THEN** it SHALL be refused, no entity SHALL be resolved and no file or network access SHALL happen

### Requirement: SCM-003 Accounts without an IBAN
A statement whose account has no IBAN but another identification SHALL be read with that identification as the account's reference (LED-008).

#### Scenario: SCM-003.a A savings account's statement
- **GIVEN** a synthetic CAMT.053 file for the account `D 000-00001` `EUR`, which has no IBAN, with interest of `24.80` `EUR`
- **WHEN** it is imported twice into `Household`
- **THEN** `Household` SHALL have one account ending in `0001` with that one transaction
