## ADDED Requirements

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

## REMOVED Requirements

### Requirement: SEB-008 A sign-in without accounts
**Reason**: Accounts without an IBAN are connected, so they are no longer a reason to refuse a sign-in.
**Migration**: SEB-010 keeps what holds for a sign-in without any account; SEB-009 covers accounts without an IBAN.
