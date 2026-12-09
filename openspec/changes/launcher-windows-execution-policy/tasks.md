## 1. Tests

- [x] 1.1 Update the twin's launcher path in the contract-test host and LCH-015.a's test (`@pytest.mark.spec("LCH-015.a")`)
- [x] 1.2 Test LCH-015.d: installer run as `irm | iex` runs it, and `autodo` by name, under policy `Restricted` (Windows), layout elsewhere
- [x] 1.3 Test LCH-019.a and LCH-019.b: running the installer again exits 0 and runs no `install`
- [x] 1.4 Test LCH-018.b: self-update migrates a leftover `bin\autodo.ps1`; uninstall removes the shim and launcher folder

## 2. Code

- [x] 2.1 `install.ps1`: launcher in `bin\launcher`, shim pointing there, leftover removed, re-run exits 0
- [x] 2.2 `autodo.ps1`: self-update and uninstall follow the new layout
- [x] 2.3 `install.sh`: re-run exits 0
- [x] 2.4 Install page and docs mention the layout where they name the path

## 3. Gate

- [ ] 3.1 Run `uv run python -m tools.gate`; every gate passes
