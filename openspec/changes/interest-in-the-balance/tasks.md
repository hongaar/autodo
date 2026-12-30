# Tasks

- [x] 1. Main prototype source (`docs/design/prototype/`)
- [ ] 2. Main prototype canvas
- [ ] 3. Bank port and Enable Banking adapter: the trait of an account; test SEB-011.a
- [ ] 4. Stored schema with its migration: interest records, the difference and its first day, how interest comes in
- [ ] 5. The check: tests LED-029.a, LED-029.b, LED-038.a to .d, with property tests that start, payments, interest and difference always make the bank's balance
- [ ] 6. Money API and screens: tests LED-039.a, LED-039.b, LED-040.a, LED-040.b, LED-040.c, and the question on Today: LED-041.a, LED-041.b, LED-041.c
- [ ] 7. Connections: test CON-024.a, and the text for a fetch that did not add up is gone
- [ ] 8. English and Dutch texts, `/gallery`, `docs/ui.md` where needed, and `site/docs/banks.md` ("When a fetch does not add up")
- [ ] 9. Backup and restore round trip covers the new records
- [ ] 10. Changelog fragment
- [ ] 11. `uv run python -m tools.gate`, and every gate passes
