## Why

The net worth page (`net-worth`, #117) shows totals per currency and converts nothing. A household or business
with holdings in several currencies still has to add those totals up by hand. The owner chose ECB reference rates
for a converted total (#117, Q33 = c), as a separate change after `net-worth` (Q36 = A). Fetching rates adds an
outbound host, so this change is in the full lane.

## What Changes

- New capability `finance/fx-rates` [FX]: exchange rates from the ECB euro reference rates.
  - An opt-in **exchange rates connection** on the connections page, off by default. It declares one host,
    `data-api.ecb.europa.eu`, and needs no credentials. It holds the instance's **reporting currency** (default
    `EUR`).
  - A daily job `fx-rates-fetch` (and the job's button on the jobs page) fetches the reference rates of **all**
    published currencies, so a request reveals nothing about which currencies the instance holds. Each fetch is
    recorded with its response as received, and fetching the same rates again adds nothing (P4).
  - Each rate is stored as the exact decimal the ECB publishes, with its currency, reference date and source
    `ECB`. Never a float (P10).
  - One conversion rule: the latest rate on or before the date, at most 7 days old, crossed through the euro,
    computed exactly and rounded once, half to even, to the target currency's minor units.
  - An exchange rates page lists the latest rate per currency and the fetch history.
- **MODIFIED NW-004**: the per-currency totals stay, and "never converts" gets one exception, NW-009.
- **ADDED NW-009**: with the exchange rates connection on, the net worth page also shows assets, liabilities and
  net worth converted into the reporting currency, and names the rate, its date and source for each currency it
  converts. If a currency has no usable rate, the page shows no converted total and names that currency.

## Capabilities

### New Capabilities
- `finance/fx-rates`: exchange rates from the ECB, how they are fetched, stored and used to convert amounts.

### Modified Capabilities
- `finance/net-worth`: NW-004 allows one exception to "no conversion", and NW-009 adds the converted total.

## Scenario IDs

| ID | Status |
|---|---|
| FX-001.a Off by default | added |
| FX-001.b Switching it on | added |
| FX-002.a Another host is refused | added |
| FX-002.b A redirect is refused | added |
| FX-002.c Requests carry no instance data | added |
| FX-003.a A fetch is recorded | added |
| FX-003.b Fetching again adds nothing | added |
| FX-004.a A failed fetch keeps the rates | added |
| FX-005.a Rates are stored exactly | added |
| FX-005.b A republished rate | added |
| FX-006.a Converting through the euro | added |
| FX-006.b Conversions are exact | added |
| FX-007.a No usable rate | added |
| FX-008.a Setting the reporting currency | added |
| NW-004.a Totals in two currencies | modified (the exchange rates connection is off) |
| NW-004.b Totals are exact | unchanged |
| NW-009.a A converted total | added |
| NW-009.b A currency without a usable rate | added |

## Constitution check

- **P1 Local runtime**: adds one outbound host, `data-api.ecb.europa.eu`, declared by the ECB adapter and listed on
  the connections page (CON-002). Its client refuses every other host and every redirect (FX-002). Nothing is
  sent while the connection is off.
- **P2 Data never leaves**: a request holds only the ECB dataset key for all currencies and a start date. No
  amount, currency choice, scope or user data (FX-002.c).
- **P4 Auditable ingestion**: every fetch is recorded with its response as received. Re-fetching is idempotent, and
  a republished rate is a new record, never an overwrite (FX-003, FX-005).
- **P5 LLM**: no model is called, no LLM egress.
- **P6 Ports and adapters**: core holds the conversion rule and knows nothing about the ECB. The ECB adapter sits
  behind a rate source port.
- **P10 Money correctness**: rates are exact decimals with source and date, conversions are exact with one
  rounding step, and the page names the rate, source and date of every conversion it shows. A converted total
  is computed when the page is shown, from stored rates. It isn't stored itself: the stored rate record is what
  it cites.
- **P3, P16**: nothing moves money. Fetching rates is a job run (JOB-001), not an assistant action, so there is
  no new tool. Switching the connection and changing the reporting currency are audited like other connection
  changes.
- **P14**: set up entirely in the UI.

Violates none.

## Impact

- New outbound host: **`data-api.ecb.europa.eu`** (HTTPS only, GET only, no credentials).
- New port, ECB adapter, store tables (migration), job, connections page section, exchange rates page, and net
  worth page changes.
- `docs/capabilities.md`: `finance/fx-rates` [FX].
- `docs/integrations.md`: the ECB data API.
