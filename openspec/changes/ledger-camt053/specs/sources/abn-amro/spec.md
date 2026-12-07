## ADDED Requirements

### Requirement: SAB-004 Reading CAMT.053 statement files
The CAMT.053 source SHALL read `camt.053.001.02` and later files. For each statement in a file it SHALL return the account's IBAN and currency, the statement id and period, the opening and closing booked balances, and each booked entry with its dates, amount, direction, counterparty, description and the bank's entry reference where given. Entries that are not booked SHALL be left out. It SHALL declare its name and version, with no network access or external effects.

#### Scenario: SAB-004.a A synthetic ABN AMRO statement
- **GIVEN** a synthetic statement in ABN AMRO's CAMT.053 layout for `NL91ABNA0417164300` `EUR` with a debit of `123.45` to `Example Plumbing` with description `Invoice 2027-001` and a credit of `50.00`
- **WHEN** the source reads it
- **THEN** it SHALL return one statement with that IBAN, currency, statement id, period and both booked balances, and the two entries with their dates, amounts, directions, counterparty and description

#### Scenario: SAB-004.b Pending entries are left out
- **GIVEN** a statement with two booked entries and one pending entry
- **WHEN** the source reads it
- **THEN** it SHALL return only the two booked entries

#### Scenario: SAB-004.c Several statements in one file
- **GIVEN** a file with statements for two accounts
- **WHEN** it is imported
- **THEN** both accounts SHALL get their transactions, and the import result SHALL count new and already known transactions per account

### Requirement: SAB-005 Malformed and unsafe files are refused
A file that is not well-formed XML, is not a CAMT.053 document, or misses an element the ledger needs (account, balances, amount, currency, credit or debit, booking date) SHALL be refused with a reason that names what is wrong, and nothing from it SHALL be added to the ledger. The source SHALL NOT resolve external entities, load DTDs or reach the network while reading, and a file that declares a DTD SHALL be refused.

#### Scenario: SAB-005.a A file that is not a CAMT.053 statement
- **WHEN** a user uploads a PDF, an XML file of another message type, or a CAMT.053 file with an entry without an amount
- **THEN** each upload SHALL be refused with a reason, and the ledger SHALL be unchanged

#### Scenario: SAB-005.b Unsafe XML is refused
- **WHEN** a CAMT.053 file declares a DTD with an external entity or a nested entity expansion
- **THEN** it SHALL be refused, no entity SHALL be resolved and no file or network access SHALL happen
