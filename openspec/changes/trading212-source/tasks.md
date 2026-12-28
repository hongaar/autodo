# Tasks

Starts after `savings-and-investments` (#601) has merged. Tests first, each tagged with its scenario ID, against a fake
Trading 212 with synthetic data.

## 1. Before building
- [ ] Merge `main`, and cite the ledger's requirements for investment accounts in the delta where it now names them in words
- [ ] Read Trading 212's API documentation again (the API is in beta)

## 2. Adapter
- [ ] Test `ST2-003.a`: Nothing but reads
- [ ] Test `ST2-002.a`: Value and history
- [ ] Test `ST2-002.b`: Fetched again
- [ ] Test `ST2-002.c`: A withdrawal's sign
- [ ] Test `ST2-004.a`: A long history
- [ ] Test `ST2-004.b`: Something unknown
- [ ] The adapter, and the fake Trading 212 for the tests

## 3. Connecting
- [ ] Test `ST2-001.a`: A key that works
- [ ] Test `ST2-001.b`: A key that does not work
- [ ] Test `ST2-001.c`: A permission is missing
- [ ] Test `CON-023.b`: The hosts are declared
- [ ] Test `CON-025.a`: One list of banks
- [ ] Connect, change the key and remove in the bank service and its API
- [ ] The sheet, in English and Dutch, and the mock data

## 4. Design and docs
- [ ] Main prototype canvas from `docs/design/prototype/`, and `docs/design/screens.md`
- [ ] Gallery page where the change needs it
- [ ] `site/docs/banks.md`: how to make the key
- [ ] `docs/integrations.md` row, `docs/capabilities.md` as living
- [ ] Changelog fragment `changelog.d/trading212-source.md`

## 5. Finish
- [ ] Run `uv run python -m tools.gate`; every gate passes
