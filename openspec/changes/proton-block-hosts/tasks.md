# Tasks: proton-block-hosts

## 1. Block-storage hosts
- [ ] 1.1 Test tagged `STO-013.d`: through the driver's proxy, `fra-storage.proton.me` and `zrh-storage.proton.me` are tunnelled; `ams-storage.proton.me`, `fra-storage.proton.me.example.com` and `account.proton.me` are refused and logged
- [ ] 1.2 List `fra-storage.proton.me` and `zrh-storage.proton.me` in the driver's `BLOCK_HOSTS`

## 2. Readable errors
- [ ] 2.1 Test tagged `STO-013.e`: a fake CLI that tries an undeclared host and fails with a stack trace gives an error naming the host and no stack trace; a failure without a refused host shows only the last line
- [ ] 2.2 Record undeclared refusals in `ConnectProxy` and build the message in `ProtonCli.run`

## 3. Docs and gate
- [ ] 3.1 Update ADR 0017 and `docs/integrations.md`; changelog fragment
- [ ] 3.2 Run `uv run python -m tools.gate`; every gate passes
