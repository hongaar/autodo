## MODIFIED Requirements

### Requirement: FX-001 The exchange rates connection is opt-in
Connections SHALL offer an exchange rates connection to the ECB, off by default, with no credentials. While it is off, autodo SHALL send no request for exchange rates to any host. While it is on, it SHALL declare the host `data-api.ecb.europa.eu`, listed with the connection (CON-002). Switching it SHALL be recorded in the audit log. Switching it off SHALL keep the stored rates.

#### Scenario: FX-001.a Off by default
- **GIVEN** a new instance
- **WHEN** a day passes, and the job `fx-rates-fetch` runs
- **THEN** no request SHALL reach any host, the job's run SHALL be recorded as skipped because the connection is off, and Connections SHALL show the exchange rates connection as off

#### Scenario: FX-001.b Switching it on
- **WHEN** `alex` switches the exchange rates connection on
- **THEN** Connections SHALL list the host `data-api.ecb.europa.eu` with the exchange rates connection, and the audit log SHALL record that `alex` switched it on

### Requirement: FX-003 Fetching rates
While the connection is on, the job `fx-rates-fetch` SHALL run daily and fetch the ECB reference rates: the whole published history the first time, and from 7 days before the latest stored reference date after that. Each fetch SHALL be recorded with its time, the period it covered, the number of rates it added, its outcome and its response as received (P4). autodo SHALL list the latest rate of each currency, and the fetches.

#### Scenario: FX-003.a A fetch is recorded
- **GIVEN** the exchange rates connection is on, and a test server answering as `data-api.ecb.europa.eu` publishes rates for `USD` and `GBP` on `2027-03-30` and `2027-03-31`
- **WHEN** the job `fx-rates-fetch` runs
- **THEN** the exchange rates SHALL list `USD` and `GBP` with their rates dated `2027-03-31` and source `ECB`, and one fetch that added 4 rates, with its response as received

#### Scenario: FX-003.b Fetching again adds nothing
- **GIVEN** the fetch of FX-003.a
- **WHEN** the job runs again and the server publishes the same rates
- **THEN** the second fetch SHALL start at `2027-03-24`, SHALL be recorded as adding 0 rates, and the stored rates SHALL be unchanged

### Requirement: FX-005 Rates are stored exactly, with their source and date
Each rate SHALL be stored as the exact decimal the ECB publishes for one euro, never as a float (P10), with its currency, its reference date, its source `ECB` and the fetch it came from. A rate that is republished with a different value for the same currency and date SHALL be stored as a new rate. The rate from the latest fetch SHALL be used, and the earlier rate SHALL be kept.

#### Scenario: FX-005.a Rates are stored exactly
- **WHEN** a fetch reads the `USD` rate `1.0832` and the `JPY` rate `162.47` dated `2027-03-31`
- **THEN** the exchange rates SHALL show exactly `1.0832` and `162.47`, each dated `2027-03-31` with source `ECB`

#### Scenario: FX-005.b A republished rate
- **GIVEN** a stored `USD` rate of `1.0832` dated `2027-03-31`
- **WHEN** a later fetch reads the `USD` rate `1.0835` for `2027-03-31`
- **THEN** conversions SHALL use `1.0835`, and the exchange rates SHALL show `1.0835` with both fetches still recorded

