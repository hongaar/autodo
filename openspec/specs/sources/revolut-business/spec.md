# sources/revolut-business Specification

## Purpose

Fetch the payments and balances of Revolut Business accounts nightly through Revolut's Business API, with a read-
only API key that the user makes and autodo checks at once.

## Requirements

### Requirement: SRB-001 Connecting Revolut Business with a read-only key
A logged-in user SHALL connect Revolut Business with an API key from Revolut's API Console, with read permissions only. autodo SHALL check the key by listing the accounts it can see, with their IBAN and currency, and the person SHALL pick an area for each (LED-008). The key SHALL be write-only (CON-003). A key that Revolut refuses SHALL be refused with Revolut's reason and nothing stored.

#### Scenario: SRB-001.a A key that works
- **GIVEN** a fake Revolut Business with one `EUR` account with a generated `FAKE` IBAN
- **WHEN** a user pastes a key, and picks `Business` for the account
- **THEN** the connection SHALL be stored with that account in `Business`, and no API answer, audit entry or log line SHALL contain the key

#### Scenario: SRB-001.b A key that does not work
- **WHEN** a user pastes a key the fake Revolut answers with `401`
- **THEN** the sheet SHALL say the key was refused, and nothing SHALL be stored

### Requirement: SRB-002 Fetching Revolut Business payments
`bank-fetch` and Fetch now SHALL fetch Revolut Business accounts as SEB-003 says for banks: the balance and the transactions in state `completed` since the last fetch, on the first fetch at most 730 days back. Transactions in another state SHALL NOT be added. Each fetch SHALL be imported as LED-027 says.

#### Scenario: SRB-002.a Completed transactions only
- **GIVEN** a Revolut account with two `completed` transactions, one `pending` and one `declined`
- **WHEN** `bank-fetch` runs
- **THEN** the account SHALL have exactly the two completed transactions

### Requirement: SRB-003 Revolut Business is read-only
The Revolut Business adapter SHALL declare the host `b2b.revolut.com` (CON-002) and the effect class `read`, and SHALL send only `GET` requests. Any other method SHALL be refused before it is sent.

#### Scenario: SRB-003.a Nothing but reads
- **GIVEN** a fake Revolut Business that records every request
- **WHEN** an account is connected and fetched, and the adapter is asked to send a `POST` to `/pay`
- **THEN** every recorded request SHALL be a `GET`, and the `POST` SHALL fail as refused without reaching the server
