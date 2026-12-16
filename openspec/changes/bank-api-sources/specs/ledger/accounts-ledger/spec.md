## ADDED Requirements

### Requirement: LED-027 A bank fetch is an import
Each fetch of an account SHALL be imported like a statement file (LED-010, LED-011): the bank's answers kept as one raw object and an import batch naming the connection and adapter version. A fetched transaction SHALL be identified by the bank's transaction id and never added twice. Its trace SHALL name the connection, the fetch and its position in it, and return the bank's answer.

#### Scenario: LED-027.a The same transactions fetched twice
- **GIVEN** an account whose fetch returned 4 booked transactions
- **WHEN** the next fetch returns the same 4 and 1 more
- **THEN** the account SHALL have 5 transactions, the import result SHALL say 1 new and 4 already known, and the store SHALL hold one raw object per fetch

#### Scenario: LED-027.b From a fetched transaction to the bank's answer
- **WHEN** the trace of a fetched transaction is read
- **THEN** it SHALL name the connection, the fetch time, the adapter and its version, and return the bank's answer that held it

### Requirement: LED-028 One account from two sources
An account that a bank connection gives and that statement files also hold (the same IBAN and currency) SHALL be one account. A transaction that both a fetch and a statement file hold SHALL be kept once: the same when both give the bank's entry reference and it is equal, or else when the booking date, amount and counterparty IBAN are equal, counting identical ones on one day apart (LED-010.c). Each source SHALL be in its trace.

#### Scenario: LED-028.a A statement after a fetch
- **GIVEN** an account with 3 fetched transactions
- **WHEN** a CAMT.053 statement for the same account is imported that holds those 3 and 2 more
- **THEN** the account SHALL have 5 transactions, and the import result SHALL say 2 new and 3 already known

#### Scenario: LED-028.b A fetch after a statement
- **GIVEN** an account known from an MT940 statement with 2 transactions without entry references
- **WHEN** a bank connection is made for that account and its first fetch holds the same 2 and 1 more
- **THEN** the account SHALL keep its area and have 3 transactions

### Requirement: LED-029 A fetch must add up
A fetch SHALL be checked like a statement (LED-012): the account's balance from the ledger after the fetch SHALL equal the booked balance the bank reports. The first fetch of an account sets the balance it starts from. A fetch that does not add up SHALL be refused as a whole, naming the account and the difference, nothing from it SHALL be added, and the next fetch SHALL try again. The account's balance SHALL be the bank's booked balance of the latest fetch, with its date.

#### Scenario: LED-029.a A fetch that adds up
- **GIVEN** an account whose last fetch left `1000.00` `EUR`
- **WHEN** a fetch returns transactions `-123.45` and `50.00` and a booked balance of `926.55` `EUR`
- **THEN** both transactions SHALL be added and the account SHALL show `926.55` `EUR` with the fetch's date

#### Scenario: LED-029.b A fetch that does not add up
- **GIVEN** the same account
- **WHEN** a fetch returns the same transactions and a booked balance of `926.50` `EUR`
- **THEN** the fetch SHALL be refused naming the account and a difference of `0.05` `EUR`, no transaction SHALL be added, and the connection SHALL say `Needs you` (CON-023)

### Requirement: LED-030 Where an account's payments come from
The Money API SHALL say for each bank account (LED-017) where its payments come from: the bank connection with the time of its last fetch, or statement files with the date of the latest statement.

#### Scenario: LED-030.a A fetched account and a statement-file account
- **GIVEN** an account fetched from the connection `Fakebank` today at `03:10`, and an account read only from a statement of `2026-12-08`
- **WHEN** the Money API lists the accounts
- **THEN** the first SHALL name `Fakebank` with that fetch time, and the second statement files with `2026-12-08`
