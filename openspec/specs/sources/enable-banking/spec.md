# sources/enable-banking Specification

## Purpose

Fetch the payments and balances of bank accounts nightly through Enable Banking, a licensed PSD2 account-
information service, in its free restricted mode: a key pair made by autodo, one sign-in per bank, read-only, with
a permission of at most 180 days that is renewed ahead of time.

## Requirements

### Requirement: SEB-001 Setting up Enable Banking once
Before the first bank is connected through Enable Banking, autodo SHALL make an RSA key pair, keep the private key only in the vault, write-only (CON-003), and offer the public key for download, with autodo's return address. The person registers their own application with these and enters its application id. Later banks SHALL reuse it.

#### Scenario: SEB-001.a The key pair is made and only its public half leaves
- **WHEN** a logged-in user starts connecting a bank through Enable Banking for the first time, downloads the public key and opens every section of the Back office
- **THEN** the download SHALL be a PEM public key, the vault SHALL hold the private key, and no API answer, audit entry or log line SHALL contain the private key

#### Scenario: SEB-001.b The application id is kept for the next bank
- **GIVEN** the application id `1a2b3c4d-0000-4000-8000-000000000001` saved with the key pair
- **WHEN** the user connects a second bank
- **THEN** autodo SHALL skip the setup and go straight to choosing the bank, and its requests SHALL be signed with the same key and carry that application id

### Requirement: SEB-002 Connecting a bank
On a choice of bank from the list (CON-023), and after the setup the first time (SEB-001), autodo SHALL ask for an authorisation for account information only, valid as long as the bank allows and at most 180 days. The person signs in at their bank in their own browser. On the return address, or the address they landed on pasted in, autodo SHALL check it answers its own request, open the session and list the accounts. Connecting SHALL be audited.

#### Scenario: SEB-002.a Two accounts at one bank
- **GIVEN** a fake Enable Banking that offers `Fakebank` in `NL` with a current account and a savings account, each with a generated `FAKE` IBAN in `EUR`
- **WHEN** a user chooses `Fakebank`, signs in, comes back to the return address and picks `Household` for both
- **THEN** a bank connection `Fakebank` SHALL be stored with both accounts in `Household` and the end of its permission, and the authorisation request SHALL have asked for account information only, valid at most 180 days

#### Scenario: SEB-002.b Coming back on another device
- **GIVEN** a user who signed in at the bank on a phone that could not reach autodo
- **WHEN** they paste the address they landed on into the sheet
- **THEN** the connection SHALL be made as if the browser had come back

#### Scenario: SEB-002.c An address that answers another request
- **WHEN** a return address arrives whose state does not match a request autodo made in the last 30 minutes
- **THEN** it SHALL be refused with a reason, and no session SHALL be opened

#### Scenario: SEB-002.d Coming back from the bank's own site
- **GIVEN** a logged-in user whose browser is on the bank's site
- **WHEN** that site sends the browser to the return address
- **THEN** the connection SHALL be made without logging in again, and Connections SHALL ask for the accounts' areas

### Requirement: SEB-003 Fetching payments
The job `bank-fetch` SHALL run once a night (02:00 to 06:00 local time) and fetch, for each account of each connection whose permission has not ended, the booked balance and booked transactions since the last fetch, the first time at most 730 days back. Fetch now on a connection SHALL run the same for that connection. A transaction that is not booked yet SHALL NOT be added; it is added by a later fetch once booked. Each fetch SHALL be imported as LED-027 says.

#### Scenario: SEB-003.a Booked payments only
- **GIVEN** a connected account whose bank holds two booked transactions and one pending
- **WHEN** `bank-fetch` runs
- **THEN** the account SHALL have the two booked transactions, and after the pending one is booked and `bank-fetch` runs again, three

#### Scenario: SEB-003.b Only what is new
- **GIVEN** an account fetched yesterday
- **WHEN** `bank-fetch` runs today
- **THEN** it SHALL ask the bank only for transactions from yesterday's fetch on, and the import result SHALL count the new and the already known ones

#### Scenario: SEB-003.c Fetch now
- **WHEN** a user presses Fetch now on a connection
- **THEN** that connection's accounts SHALL be fetched at once, and its row SHALL say when it was fetched

### Requirement: SEB-004 Enable Banking is read-only
The Enable Banking adapter SHALL declare the host `api.enablebanking.com` (CON-002) and the effect class `read`. It SHALL send only `GET` requests, plus `POST /auth` and `POST /sessions` to start and open a permission to read and `DELETE /sessions/<id>` to end one. Any other method or path SHALL be refused before it is sent.

#### Scenario: SEB-004.a Nothing but reads
- **GIVEN** a fake Enable Banking that records every request
- **WHEN** a bank is connected, fetched, renewed and removed, and the adapter is asked to send a `POST` to `/payments`
- **THEN** the recorded requests SHALL be only those methods and paths, and the `POST /payments` SHALL fail as refused without reaching the server

### Requirement: SEB-005 Renewing the permission
A bank connection SHALL show when its permission ends. The end SHALL be a deadline: a todo `Renew your bank connection: <bank>` due on that day SHALL come up 14 days before (BRF-008). Renew SHALL be the bank sign-in again; it SHALL keep the connection, its accounts and their areas, and close the todo. When the permission has ended, the connection SHALL say `Needs you` with Renew, and `bank-fetch` SHALL skip it.

#### Scenario: SEB-005.a A card two weeks ahead
- **GIVEN** a connection `Fakebank` whose permission ends on `2026-12-20`
- **WHEN** the daily check runs on `2026-12-05` and on `2026-12-06`
- **THEN** no todo SHALL exist after the first check, and after the second exactly one todo `Renew your bank connection: Fakebank` due `2026-12-20`

#### Scenario: SEB-005.b Renewing keeps everything
- **GIVEN** that connection with two accounts in `Household` and `Business`, and its renewal todo
- **WHEN** the user renews and signs in at the bank again
- **THEN** the connection SHALL have a new end date, the same two accounts in the same areas, and the todo SHALL be done

#### Scenario: SEB-005.c An ended permission
- **GIVEN** a connection whose permission ended yesterday
- **WHEN** `bank-fetch` runs and a user opens Connections
- **THEN** no request SHALL be sent for it, and its row SHALL say `Needs you` with Renew

### Requirement: SEB-006 Removing a bank connection
Removing a bank connection SHALL end its session at Enable Banking, delete its credentials, and stop fetching. Its accounts and their transactions SHALL stay in the ledger. Removing SHALL be audited.

#### Scenario: SEB-006.a Removed, history kept
- **GIVEN** a connection with an account holding 12 fetched transactions
- **WHEN** a user removes the connection
- **THEN** a `DELETE /sessions/<id>` SHALL be sent, the account and its 12 transactions SHALL remain, and `bank-fetch` SHALL no longer fetch it

### Requirement: SEB-007 Each account picks its area
The person SHALL pick an area for each account a new connection gives, or leave it out (LED-008); an account already known keeps its area, and a left-out account is not fetched. An account the bank calls a business account SHALL carry a warning that Enable Banking's free use is meant for the person's own accounts, and SHALL still be connectable.

#### Scenario: SEB-007.a A business account
- **GIVEN** a fake bank that gives one personal and one business account
- **WHEN** the accounts are listed for their areas
- **THEN** only the business account SHALL carry the warning, and both SHALL be connectable

#### Scenario: SEB-007.b An account left out
- **GIVEN** a fake bank that gives a current account and a savings account
- **WHEN** a user picks `Household` for the current account and leaves the savings account out
- **THEN** only the current account SHALL be connected and fetched

### Requirement: SEB-009 Accounts without an IBAN
An account a bank gives without an IBAN SHALL be connected like any other, known by the identification Enable Banking keeps the same between sessions (LED-008), and shown with the bank's name for it and the end of its number where the bank gives one. Renewing (SEB-005) SHALL match it by that identification. An account Enable Banking marks as savings SHALL get the kind `savings` (LED-033).

#### Scenario: SEB-009.a A currency balance without an IBAN
- **GIVEN** a fake bank with a `EUR` account with a generated `FAKE` IBAN and a `USD` balance without one
- **WHEN** a user signs in there, picks `Household` for both, and `bank-fetch` runs
- **THEN** both accounts SHALL be in `Household` with their transactions and balances

#### Scenario: SEB-009.b Renewed
- **GIVEN** that connection, and a fake bank that gives every account a new session id on each sign-in
- **WHEN** the user renews and `bank-fetch` runs
- **THEN** the connection SHALL have the same two accounts in `Household`, and both SHALL be fetched

### Requirement: SEB-010 A sign-in that gives no accounts
When a sign-in at a bank gives no account that can be connected, autodo SHALL connect or renew nothing, end the session, and say why.

#### Scenario: SEB-010.a No accounts passed on
- **GIVEN** a fake Enable Banking where no account at `Fakebank` is linked to the application, so its session lists none
- **WHEN** a user signs in at `Fakebank` and comes back
- **THEN** no connection SHALL be stored or changed, the session SHALL be ended, and Connections SHALL say to link the accounts at Enable Banking, with a link there

### Requirement: SEB-011 Banks that can add interest to the balance
The Enable Banking adapter SHALL know which banks can add interest to the balance without a transaction, and say so of their accounts, so that Today asks about it (LED-041): `Wise`. About an account at any other bank Today SHALL NOT ask.

#### Scenario: SEB-011.a Wise and another bank
- **GIVEN** a fake Enable Banking with an account at `Wise` and one at `Fakebank`, each fetched once with `1000.00` `EUR`
- **WHEN** the next day both have no transactions and a booked balance of `1000.35` `EUR`
- **THEN** both SHALL have a difference of `0.35` `EUR` and no interest yet, and Today SHALL ask about the account at `Wise` only
