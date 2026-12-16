## 1. Spec and prototype
- [x] 1.1 Delta specs for SEB, SRB, CON, LED and JOB; prototype draft (Connections > Bank, Today renewal card, Money account line)

## 2. Ports, adapters and contract tests
- [ ] 2.1 `BankSource` port and the `Fetch` shape; fake Enable Banking and fake Revolut servers in tests
- [ ] 2.2 Enable Banking adapter: key pair, signed requests, banks, auth, session, accounts, fetch; tests SEB-001.a, SEB-001.b, SEB-002.a, SEB-002.b, SEB-002.c, SEB-004.a
- [ ] 2.3 Revolut Business adapter; tests SRB-001.a, SRB-001.b, SRB-002.a, SRB-003.a

## 3. Core
- [ ] 3.1 Bank connections, accounts and areas (migration adds the tables); tests SEB-007.a, SEB-007.b, SEB-006.a, CON-023.b
- [ ] 3.2 A fetch as an import, matching across sources, the balance check; tests LED-027.a, LED-027.b, LED-028.a, LED-028.b, LED-029.a, LED-029.b
- [ ] 3.3 `bank-fetch` job, Fetch now, booked only; tests SEB-003.a, SEB-003.b, SEB-003.c, JOB-004.d
- [ ] 3.4 Consent end as a deadline, Renew, ended connections; tests SEB-005.a, SEB-005.b, SEB-005.c

## 4. API and screens
- [ ] 4.1 `/api/connections/bank` and `/bank/back`; Money accounts say their source; tests CON-023.a, CON-024.a, CON-025.a, LED-030.a
- [ ] 4.2 Connections > Bank and the Connect a bank sheet, Money's account line, the gallery page; browser tests for CON-023.a and SEB-002.a
- [ ] 4.3 Main prototype, `docs/ui.md` and `docs/redesign/` guidelines, user docs page on connecting a bank, `docs/capabilities.md` (SEB, SRB living; SWI dropped)

## 5. Finish
- [ ] 5.1 `changelog.d/bank-api-sources.md`
- [ ] 5.2 Run `uv run python -m tools.gate`; every gate passes
