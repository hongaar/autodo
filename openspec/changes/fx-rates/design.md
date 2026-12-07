## Context

`net-worth` totals per currency (NW-004). The owner chose ECB reference rates for a converted total (#117, Q33 = c,
Q36 = A). The ECB publishes euro reference rates for about 30 currencies once per TARGET working day, through its
SDMX data API at `data-api.ecb.europa.eu`. The API is public, needs no key, and serves CSV.

## Goals / Non-Goals

**Goals:** an opt-in source of exchange rates that sends nothing about the instance, stores rates exactly and
auditably, and one conversion rule (FX-006, FX-007) that the net worth page (and later VAT and reconciliation) can share.

**Non-Goals:** rates the user types in; other rate sources; converting single lines on the net worth page; a
history chart; converting anything stored. A conversion is shown, never written back.

## Decisions

### Ports and adapters
- `ports/fx_rates.py`: a `RateSource` port, `fetch(since: date | None) -> FetchResult` (raw body, parsed
  `(currency, reference_date, rate: Decimal)` rows, the period covered), and a `RateStore` port.
- `adapters/fx/ecb.py`: the ECB adapter. It declares `HOSTS = ("data-api.ecb.europa.eu",)` and sends every
  request through the egress allowlist (`adapters/net/egress.py`), with redirects off. It parses CSV with the
  standard library and turns each `OBS_VALUE` into a `Decimal` from its text, never through `float`.
- `core/fx/`: the conversion rule (FX-006, FX-007) as pure functions over `Decimal` and integer minor units. Core never
  imports the adapter (import-linter).
- `adapters/sqlite/fx_store.py` and a migration: `fx_fetches` (id, started, finished, outcome, period, row count,
  response body, adapter version) and `fx_rates` (source, currency, reference date, rate as text, fetch id,
  fetched at). A unique key on (source, currency, reference date, rate) makes re-fetching idempotent. A different
  rate for the same currency and date is a new row, and the row from the latest fetch wins.

### The request
`GET https://data-api.ecb.europa.eu/service/data/EXR/D..EUR.SP00.A?startPeriod=<date>&format=csvdata&detail=dataonly`.
The empty currency dimension (`D..EUR`) asks for every currency. The request therefore holds no currency picked
from the instance, and its only variable part is the start date. The first fetch starts at the start of the
series (`1999-01-04`), so any past page date can be converted. This is a single download of a few megabytes.
Later fetches start 7 days before the latest stored reference date, which picks up late revisions. No cookies or
custom headers are sent, and the User-Agent is a generic `autodo`.

### Conversion
The ECB quotes `1 EUR = r X`. Converting `a` minor units of `X` to `Y` on date `D`:
`value = a / 10^e(X) / r(X) * r(Y)`, with `r(EUR) = 1`, then rounded once, half to even, to `Y`'s minor units
(`e` from ISO 4217). `r(C)` is the latest rate for `C` dated on or before `D` and no more than 7 days before `D`.
Seven days covers weekends and TARGET holidays (the longest gap is Easter, 4 days). An older rate means the
fetch job isn't working, and the conversion is refused rather than quietly using an old rate.

The `Decimal` context uses 28 significant digits, and every intermediate stays a `Decimal`. For the net worth
page, each currency's assets and liabilities are converted separately and summed, and net worth is converted
assets minus converted liabilities. That keeps the identity `assets − liabilities = net worth` exact after
rounding (as NW-004.b does for the per-currency totals).

### Connection
The connections page gets an "Exchange rates (ECB)" section: a switch (off by default), the reporting currency
(`EUR`, or any currency the ECB publishes), and the declared host listed with the other hosts (CON-002.c). There
are no credentials, so CON-003 doesn't apply. The connection is portable (it depends on no host service).
Switching it off stops the job from sending anything. Stored rates stay, but conversions stop being shown,
because the page converts only while the connection is on. Changes are written to the audit log.

### Job
`fx-rates-fetch` runs daily at 16:30 Europe/Amsterdam, after the ECB publishes at about 16:00 CET. It is recorded
like every job (JOB-001) and can be started from the jobs page (JOB-005). While the connection is off, the job
records a run that was skipped, sends nothing and doesn't fail. A failed fetch (network, HTTP error, unparseable
body) is a failed run (JOB-004) and stores no rates. Its fetch record keeps the reason.

## What leaves the machine
Only the GET above, through the ECB adapter, to `data-api.ecb.europa.eu`. No instance data is sent.

## Risks / Trade-offs
- The ECB changes its API → the contract test runs against a recorded CSV fixture. A live check isn't part of the
  gate (no network in CI), and the job fails visibly.
- The first download is a few MB → it happens once, when the connection is switched on.
- Revised rates → kept as new rows, the latest fetch wins, history is kept (P4).
- A user may expect rates for currencies the ECB doesn't publish → such a currency has no usable rate, so the
  page shows no converted total and names it (NW-009.b).
