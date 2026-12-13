## 1. Vault and core
- [x] 1.1 Passkey slots in the vault header: derive, wrap, unwrap, bound to vault and slot id; tests VLT-001.d, VLT-002.d
- [x] 1.2 Host names that allow a passkey (DNS names served by the certificate, not IP addresses); test USR-010.c

## 2. WebAuthn adapter and API
- [x] 2.1 Add `webauthn` (py_webauthn); adapter that builds options and checks responses; ADR 0021
- [x] 2.2 A software authenticator with PRF for tests (synthetic keys only)
- [x] 2.3 Adding, listing and removing passkeys, with audit; tests USR-010.a, USR-010.b, USR-010.d, USR-010.e, USR-010.f, USR-010.g
- [x] 2.4 Passkey login: options, assertion, unlock, session, lockout; tests USR-004.d, USR-004.e

## 3. App
- [x] 3.1 Login screen: passkey first, name and password as the backup, IP-address line; tests CFG-021.b, CFG-021.c, CFG-021.d
- [x] 3.2 Offer after a password login, once per browser; tests CFG-031.a, CFG-031.b
- [x] 3.3 Setting up: offer a passkey after the recovery sheet; test CFG-031.c
- [x] 3.4 Rename This computer to This installation everywhere (app, texts, docs, prototype); who can log in; test CFG-013.d
- [x] 3.5 Your profile: name, picture, password, passkeys, Log out; tests CFG-032.a, CFG-032.b, USR-011.a, USR-011.b, USR-011.c
- [x] 3.6 Gallery, Dutch and English texts, docs/ui.md and the redesign guidelines

## 4. Finish
- [ ] 4.1 Run `uv run python -m tools.gate`; every gate passes
