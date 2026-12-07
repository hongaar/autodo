## MODIFIED Requirements

### Requirement: NW-004 Totals per currency
The net worth page SHALL show, for each currency that occurs on it, the total of the assets, the total of the liabilities, and the net worth (assets minus liabilities), in minor units of that currency. It SHALL NOT convert between currencies, except for the converted total of NW-009. A holding with no valuation on or before the page's date SHALL be listed with `no value` and SHALL NOT count. Pensions SHALL NOT count in these totals (NW-006).

#### Scenario: NW-004.a Totals in two currencies
- **GIVEN** in `Household`: an account with balance `926.55` `EUR`, the asset `Example Savings` at `5000.00` `EUR`, the liability `Example Mortgage` at `200000.00` `EUR`, the asset `Example Brokerage` at `1000.00` `USD`, and the asset `Example Car` with no valuation, and the exchange rates connection is off
- **WHEN** a user opens the net worth page for `Household`
- **THEN** it SHALL show for `EUR` assets `5926.55`, liabilities `200000.00` and net worth `-194073.45`, for `USD` assets `1000.00`, liabilities `0.00` and net worth `1000.00`, no converted total, and `Example Car` with `no value`

#### Scenario: NW-004.b Totals are exact
- **WHEN** any set of balances and valuations in any supported currencies is totalled (property-based)
- **THEN** each currency's net worth SHALL equal the sum of its signed amounts in minor units exactly, assets minus liabilities SHALL equal the net worth, and no float SHALL be involved

## ADDED Requirements

### Requirement: NW-009 A converted total
While the exchange rates connection is on (FX-001), the net worth page SHALL also show a total in the reporting currency (FX-008): each currency's assets and liabilities converted on the page's date (FX-006) and summed, and the net worth as converted assets minus converted liabilities. It SHALL name, for each currency it converted, the rate, its reference date and its source. If a currency has no usable rate (FX-007), the page SHALL show no converted total and SHALL name that currency.

#### Scenario: NW-009.a A converted total
- **GIVEN** in `Household`: the asset `Example Savings` at `5000.00` `EUR`, the asset `Example Brokerage` at `1000.00` `USD` and the liability `Example Loan` at `500.00` `GBP`, the exchange rates connection is on with reporting currency `EUR`, and the rates `USD` `1.0800` and `GBP` `0.8500` dated `2027-03-31`
- **WHEN** a user opens the net worth page for `Household` as of `2027-04-01`
- **THEN** it SHALL show the per-currency totals, and a converted total in `EUR` of assets `5925.93`, liabilities `588.24` and net worth `5337.69`, naming `USD` `1.0800` and `GBP` `0.8500` dated `2027-03-31`, source `ECB`

#### Scenario: NW-009.b A currency without a usable rate
- **GIVEN** the holdings of NW-009.a, but the latest stored `GBP` rate is dated `2027-03-20`
- **WHEN** a user opens the net worth page for `Household` as of `2027-04-01`
- **THEN** it SHALL show the per-currency totals, no converted total, and a reason naming `GBP` as having no rate within 7 days of `2027-04-01`
