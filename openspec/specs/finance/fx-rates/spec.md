# finance/fx-rates Specification

## Purpose

Exchange rates for converting amounts between currencies: the ECB's euro reference rates, fetched only while the user has switched the exchange rates connection on, from one declared host (P1) and with no instance data in the request (P2). Every fetch is recorded with its answer as received (P4), every rate is stored as the exact published decimal with its source and date, and a conversion goes through the euro with one rounding step and names the rates it used (P10). Nothing moves money (P3) or calls a model.

## Requirements

### Requirement: FX-001 The exchange rates connection is opt-in
The connections page SHALL offer an exchange rates connection to the ECB, off by default, with no credentials. While it is off, autodo SHALL send no request for exchange rates to any host. While it is on, it SHALL declare the host `data-api.ecb.europa.eu`, listed with the connection (CON-002). Switching it SHALL be recorded in the audit log. Switching it off SHALL keep the stored rates.

#### Scenario: FX-001.a Off by default
- **GIVEN** a new instance
- **WHEN** a day passes, and a user starts the job `fx-rates-fetch` from the jobs page
- **THEN** no request SHALL reach any host, the job's run SHALL be recorded as skipped because the connection is off, and the connections page SHALL show the exchange rates connection as off

#### Scenario: FX-001.b Switching it on
- **WHEN** `alex` switches the exchange rates connection on
- **THEN** the connections page SHALL list the host `data-api.ecb.europa.eu` with the exchange rates connection, and the audit log SHALL record that `alex` switched it on

### Requirement: FX-002 Only the ECB is reached
The exchange rates client SHALL send requests only to `data-api.ecb.europa.eu`, over HTTPS. A request to any other host, including a redirect target, SHALL be refused before any byte is sent to that host. A request SHALL ask for the rates of every currency the ECB publishes and SHALL carry no data from the instance: no amount, no currency taken from its holdings or accounts, no scope, user or credential.

#### Scenario: FX-002.a Another host is refused
- **WHEN** the exchange rates client is asked to send a request to `other.example.net`
- **THEN** the request SHALL fail as refused, and a server listening as `other.example.net` SHALL receive nothing

#### Scenario: FX-002.b A redirect is refused
- **GIVEN** a server answering as `data-api.ecb.europa.eu` with a redirect to `other.example.net`
- **WHEN** the job `fx-rates-fetch` runs
- **THEN** the redirect SHALL NOT be followed, the run SHALL fail with a reason naming the refused host, and no rate SHALL be stored

#### Scenario: FX-002.c Requests carry no instance data
- **GIVEN** an instance with holdings in `USD` and `JPY`, in the scope `Household`
- **WHEN** the job `fx-rates-fetch` runs against a test server answering as `data-api.ecb.europa.eu`
- **THEN** the request the server receives SHALL ask for all currencies, and SHALL contain none of `USD`, `JPY`, `Household`, a user name or a session cookie

### Requirement: FX-003 Fetching rates
While the connection is on, the job `fx-rates-fetch` SHALL run daily, and from the jobs page (JOB-005), and fetch the ECB reference rates: the whole published history the first time, and from 7 days before the latest stored reference date after that. Each fetch SHALL be recorded with its time, the period it covered, the number of rates it added, its outcome and its response as received (P4). An exchange rates page SHALL list the latest rate of each currency, and the fetches.

#### Scenario: FX-003.a A fetch is recorded
- **GIVEN** the exchange rates connection is on, and a test server answering as `data-api.ecb.europa.eu` publishes rates for `USD` and `GBP` on `2027-03-30` and `2027-03-31`
- **WHEN** the job `fx-rates-fetch` runs
- **THEN** the exchange rates page SHALL list `USD` and `GBP` with their rates dated `2027-03-31` and source `ECB`, and one fetch that added 4 rates, with its response as received

#### Scenario: FX-003.b Fetching again adds nothing
- **GIVEN** the fetch of FX-003.a
- **WHEN** the job runs again and the server publishes the same rates
- **THEN** the second fetch SHALL start at `2027-03-24`, SHALL be recorded as adding 0 rates, and the stored rates SHALL be unchanged

### Requirement: FX-004 A failed fetch stores nothing
A fetch that gets no answer, an HTTP error, or a body that cannot be read SHALL fail the job's run with its reason (JOB-004), SHALL be recorded as failed with that reason, and SHALL store no rates.

#### Scenario: FX-004.a A failed fetch keeps the rates
- **GIVEN** the stored rates of FX-003.a
- **WHEN** the job runs and the server answers with HTTP status `503`, and then with a body that is not the expected CSV
- **THEN** both runs SHALL fail with their reason on the dashboard, both fetches SHALL be recorded as failed, and the stored rates SHALL be unchanged

### Requirement: FX-005 Rates are stored exactly, with their source and date
Each rate SHALL be stored as the exact decimal the ECB publishes for one euro, never as a float (P10), with its currency, its reference date, its source `ECB` and the fetch it came from. A rate that is republished with a different value for the same currency and date SHALL be stored as a new rate. The rate from the latest fetch SHALL be used, and the earlier rate SHALL be kept.

#### Scenario: FX-005.a Rates are stored exactly
- **WHEN** a fetch reads the `USD` rate `1.0832` and the `JPY` rate `162.47` dated `2027-03-31`
- **THEN** the exchange rates page SHALL show exactly `1.0832` and `162.47`, each dated `2027-03-31` with source `ECB`

#### Scenario: FX-005.b A republished rate
- **GIVEN** a stored `USD` rate of `1.0832` dated `2027-03-31`
- **WHEN** a later fetch reads the `USD` rate `1.0835` for `2027-03-31`
- **THEN** conversions SHALL use `1.0835`, and the exchange rates page SHALL show `1.0835` with both fetches still recorded

### Requirement: FX-006 Converting an amount
An amount in minor units SHALL be converted to another currency through the euro: divided by the source currency's rate and multiplied by the target currency's rate, the rate of `EUR` being `1`, using the rates of FX-007. The result SHALL be computed exactly and rounded once, half to even, to the target currency's minor units (ISO 4217). Each conversion SHALL name the rates it used, with their reference dates and source.

#### Scenario: FX-006.a Converting through the euro
- **GIVEN** the rates `USD` `1.0800` and `GBP` `0.8500`, both dated `2027-03-31`
- **WHEN** `100.00` `USD` is converted to `GBP` on `2027-04-01`
- **THEN** the result SHALL be `78.70` `GBP`, naming `USD` `1.0800` and `GBP` `0.8500` dated `2027-03-31`, source `ECB`

#### Scenario: FX-006.b Conversions are exact
- **WHEN** any amount in any supported currency is converted with any positive rates (property-based)
- **THEN** no float SHALL be involved, converting to the same currency or from `EUR` to `EUR` SHALL return the amount unchanged, and the result SHALL differ from the exact quotient by at most half a minor unit, a tie rounding to the even minor unit

### Requirement: FX-007 A usable rate
A conversion on a date SHALL use, for each currency other than `EUR`, the latest stored rate dated on or before that date and no more than 7 days before it. If a currency has no such rate, the conversion SHALL be refused with a reason naming the currency and the date.

#### Scenario: FX-007.a No usable rate
- **GIVEN** the latest stored `GBP` rate is dated `2027-03-20`
- **WHEN** `500.00` `GBP` is converted to `EUR` on `2027-04-01`
- **THEN** the conversion SHALL be refused with a reason naming `GBP` and `2027-04-01`

### Requirement: FX-008 Reporting currency
The exchange rates connection SHALL hold a reporting currency, `EUR` by default. A user MAY set it to `EUR` or to any currency that has a stored rate. Any other value SHALL be refused. A change SHALL be recorded in the audit log.

#### Scenario: FX-008.a Setting the reporting currency
- **GIVEN** the exchange rates connection is on, with stored rates for `USD` and `GBP`
- **WHEN** `alex` sets the reporting currency to `USD`, and then to `XYZ`
- **THEN** the reporting currency SHALL be `USD`, the audit log SHALL record the change by `alex`, and `XYZ` SHALL be refused with a reason
