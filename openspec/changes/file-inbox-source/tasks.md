## 1. Storage: the inbox ability

- [ ] 1.1 Port: `inbox` capability, `inbox_list`, `inbox_get` and `inbox_move`, path checks; object names under `inbox/` refused
- [ ] 1.2 Contract suite: inbox checks for drivers with the ability (`STO-016.a`); fake Proton CLI with an inbox folder (`STO-016.b`)
- [ ] 1.3 `proton_drive`: create `inbox` on connect, list recursively, download and move by path

## 2. Intake

- [ ] 2.1 Tests `INB-001.a`, `INB-001.b`: `inbox_file` items, raw objects, duplicates
- [ ] 2.2 `inbox` module, `inbox_file` table and migration, `InboxService.take()`
- [ ] 2.3 Tests `INB-004.a`, `INB-004.b`, `INB-004.c`: placement with `scope.assign` and its request
- [ ] 2.4 Tests `INB-005.a` to `INB-005.d`; ledger `from_inbox`, archive routing, waiting retries

## 3. Ways in

- [ ] 3.1 Tests `INB-002.a` to `INB-002.c`: upload form, `Detect automatically`, 50 MB limit
- [ ] 3.2 Tests `INB-003.a` to `INB-003.d`: `inbox-sweep` job; default scope setting
- [ ] 3.3 `JOB-001` job list and `CTR-006.g` schedule test
- [ ] 3.4 Tests `INB-007.a` to `INB-007.d`: `inbox.archive` tool, inverse, name clashes, autonomy

## 4. Pages

- [ ] 4.1 Tests `INB-006.a`, `INB-006.b` (pytest-playwright): `File inbox` page, `Add files` links, Cloud storage page and setup wizard text
- [ ] 4.2 `scripts/ui shots` for the new page, light, dark and phone

## 5. Finish

- [ ] 5.1 Registry: mark `ingestion/file-inbox` (`INB`) living in `docs/capabilities.md`; changelog fragment
- [ ] 5.2 Run `uv run python -m tools.gate`; every gate passes
