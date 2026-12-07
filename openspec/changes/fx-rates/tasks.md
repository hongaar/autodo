## 1. Registry and docs

- [ ] 1.1 Add `finance/fx-rates` [FX] to `docs/capabilities.md` (planned, then living on archive) and the ECB data API to `docs/integrations.md`
- [ ] 1.2 Update the Purpose of `finance/net-worth` on archive: totals are per currency, with a converted total when exchange rates are on

## 2. Conversion rule (core)

- [ ] 2.1 Tests tagged `FX-006.a`, `FX-006.b` (hypothesis) and `FX-007.a`, then the pure conversion in `core/fx/`

## 3. Storage

- [ ] 3.1 Migration and store for fetches and rates (exact decimal text, source, reference date, fetch id); tests tagged `FX-005.a` and `FX-005.b`

## 4. ECB adapter and job

- [ ] 4.1 Rate source port, ECB adapter on the egress allowlist with a recorded CSV fixture; contract tests tagged `FX-002.a`, `FX-002.b` and `FX-002.c` against a local test server
- [ ] 4.2 Job `fx-rates-fetch` (daily, startable from the jobs page, skipped while off); tests tagged `FX-003.a`, `FX-003.b` and `FX-004.a`

## 5. UI

- [ ] 5.1 Exchange rates connection on the connections page (switch, reporting currency, declared host, audit); tests tagged `FX-001.a`, `FX-001.b` and `FX-008.a`
- [ ] 5.2 Exchange rates page (latest rate per currency, fetches), added to the UI page coverage
- [ ] 5.3 Converted total on the net worth page; tests tagged `NW-004.a` (updated), `NW-009.a` and `NW-009.b`; `NW-004.b` still passes

## 6. Finish

- [ ] 6.1 Changelog fragment `changelog.d/fx-rates.md`
- [ ] 6.2 Run `uv run python -m tools.gate`; every gate passes
