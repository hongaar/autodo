## 1. API

- [ ] 1.1 Tests tagged CFG-011.e, CON-016.b, CFG-033.a, CFG-033.b, CFG-033.c, CFG-033.d against the JSON API (fake IMAP server)
- [ ] 1.2 Web mail links on/off stored with the connection (CON-016), audited; the Mail API names no web mail when off
- [ ] 1.3 Details answer: sign-in, certificate (state and fingerprint), web mail, tidy settings, older-mail start
- [ ] 1.4 Endpoints: trust the certificate, web mail links on/off, tidy settings and on/off, count and confirm older mail
- [ ] 1.5 Connections row: `Check the certificate` for a certificate not trusted or changed

## 2. Screen

- [ ] 2.1 Details sheet, sign-in form, certificate, tidy settings and older-mail sheets, texts en and nl
- [ ] 2.2 Adding a mailbox with an untrusted certificate goes on to the certificate sheet
- [ ] 2.3 UI tests (pytest-playwright) for CFG-033.a and CFG-033.c; vitest for the sheets
- [ ] 2.4 Gallery page and `docs/ui.md`; main prototype updated

## 3. Finish

- [ ] 3.1 Run `uv run python -m tools.gate`, and every gate must pass
