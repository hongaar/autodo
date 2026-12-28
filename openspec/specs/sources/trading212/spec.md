# sources/trading212 Specification

## Purpose

Fetch the total value of a Trading 212 account with its deposits, withdrawals, dividends and interest nightly through
Trading 212's API, with a read-only API key and its secret that the user makes and autodo checks at once.

## Requirements

### Requirement: ST2-001 Connecting Trading 212 with a read-only key
A logged-in user SHALL connect a Trading 212 account with an API key and its secret, made in the Trading 212 app. The sheet SHALL say which permissions to tick: account data, dividend history and transaction history, and nothing about orders. autodo SHALL check the key and those permissions before it stores anything. The person SHALL then pick an area for the account (LED-008), an investment account (LED-033). The key and secret SHALL be write-only (CON-003).

#### Scenario: ST2-001.a A key that works
- **GIVEN** a fake Trading 212 with one `EUR` account with a made-up number
- **WHEN** a user pastes a key and its secret, and picks `Household` for the account
- **THEN** the connection SHALL be stored with that investment account in `Household`, and no API answer, audit entry or log line SHALL contain the key or the secret

#### Scenario: ST2-001.b A key that does not work
- **WHEN** a user pastes a key and secret the fake Trading 212 answers with `401`
- **THEN** the sheet SHALL say the key was refused, and nothing SHALL be stored

#### Scenario: ST2-001.c A permission is missing
- **GIVEN** a key that may see the account and the transactions, but not the dividends
- **WHEN** a user pastes it with its secret
- **THEN** the sheet SHALL say that the permission for dividend history is missing, and nothing SHALL be stored

### Requirement: ST2-002 Fetching a Trading 212 account
`bank-fetch` and Fetch now SHALL fetch a Trading 212 account's total value (LED-034), which is its investments plus all its cash, and its deposits, withdrawals, dividends and interest (LED-035) since the last fetch, or on the first fetch all of them. A transfer SHALL be a deposit or a withdrawal by its sign. Fees and trades SHALL NOT become transactions. Each fetch SHALL be imported as LED-027 says.

#### Scenario: ST2-002.a Value and history
- **GIVEN** a fake Trading 212 account with investments worth `2900.00` `EUR`, `250.40` `EUR` in cash of which `50.00` is reserved for orders, a deposit of `3000.00`, a dividend of `6.40`, interest of `0.12` and a fee of `1.00` `EUR`
- **WHEN** `bank-fetch` runs for the first time
- **THEN** the account SHALL be worth `3150.40` `EUR` and have exactly the deposit, the dividend and the interest as transactions

#### Scenario: ST2-002.b Fetched again
- **GIVEN** that account, fetched once
- **WHEN** a dividend of `5.00` `EUR` is paid and `bank-fetch` runs twice
- **THEN** the account SHALL have exactly one transaction more

#### Scenario: ST2-002.c A withdrawal's sign
- **GIVEN** a fake Trading 212 that gives one withdrawal as `200.00` and another as `-100.00` `EUR`
- **WHEN** `bank-fetch` runs
- **THEN** the account SHALL have transactions of `-200.00` and `-100.00` `EUR`

### Requirement: ST2-003 Trading 212 is read-only
The Trading 212 adapter SHALL declare the host `live.trading212.com` (CON-002) and the effect class `read`, and SHALL send only `GET` requests for the account's summary, transactions and dividends. Any other request SHALL be refused before it is sent, whatever the key allows.

#### Scenario: ST2-003.a Nothing but reads
- **GIVEN** a fake Trading 212 that records every request, and a key that may place orders
- **WHEN** an account is connected and fetched, and the adapter is asked to send a `POST` for a market order and a `GET` for the open orders
- **THEN** every recorded request SHALL be one of the three reads, and the other two SHALL fail as refused without reaching the server

### Requirement: ST2-004 Limits and unknown kinds
At a rate limit autodo SHALL wait as long as Trading 212 asks and then go on. A transaction of a kind autodo does not know SHALL refuse the whole fetch.

#### Scenario: ST2-004.a A long history
- **GIVEN** a fake Trading 212 with 120 dividends in pages of at most 50, that answers the second page with `429` once
- **WHEN** `bank-fetch` runs for the first time
- **THEN** the account SHALL have all 120 dividends, none of them twice

#### Scenario: ST2-004.b Something unknown
- **GIVEN** a connected account
- **WHEN** a fetch gives a transaction of a kind autodo does not know
- **THEN** nothing of that fetch SHALL be added, and the connection SHALL say `Needs you` (CON-024)
