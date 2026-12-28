# Tasks

Tests first, each tagged with its scenario ID.

## 1. Accounts without an IBAN, and the kind
- [ ] Test `LED-033.a`: The bank says it is savings
- [ ] Test `LED-033.b`: Changed by a user
- [ ] Test `LED-008.c`: An account without an IBAN
- [ ] Test `SCM-003.a`: A savings account's statement
- [ ] Test `SEB-009.a`: A currency balance without an IBAN
- [ ] Test `SEB-009.b`: Renewed
- [ ] Test `SEB-010.a`: No accounts passed on
- [ ] Ledger schema, ports, `banks.py` and both adapters: reference, number, kind
- [ ] Move the test of SEB-008.a to SEB-010.a; drop the one of SEB-008.b
- [ ] Action `ledger.change_account`

## 2. Investment accounts, categories, quiet accounts
- [ ] Test `REC-010.a`: Interest that equals a bill
- [ ] Test `CAT-006.a`: The other half comes later
- [ ] Test `CAT-006.b`: Two could fit
- [ ] Test `CAT-006.c`: Everyday accounts are not paired
- [ ] Test `CAT-006.d`: Payments to an account by hand
- [ ] Test `CAT-006.e`: A user's choice stays
- [ ] Test `CAT-007.a`: Interest and dividends
- [ ] Test `SUB-020.a`: A monthly deposit
- [ ] Test `LED-034.a`: The market moved
- [ ] Test `LED-035.a`: A dividend corrected
- [ ] Test `LED-035.b`: Another currency
- [ ] Test `LED-018.b`: Savings in a business
- [ ] Entry types, `check_fetch`, and a fake broker for the tests
- [ ] Pairing in core, rules in `categories.py`
- [ ] Reconciliation and subscriptions skip these accounts

## 3. Accounts by hand
- [ ] Test `NW-011.a`: Added, and undone
- [ ] Test `NW-011.b`: Earlier payments count too
- [ ] Test `NW-012.a`: Moved in since
- [ ] Test `NW-012.b`: Updated
- [ ] Test `NW-012.c`: No todo
- [ ] Test `NW-013.a`: Removed, and brought back
- [ ] Holding fields and actions

## 4. Money screen
- [ ] Test `LED-036.a`: Savings
- [ ] Test `LED-036.b`: Investments
- [ ] Test `LED-036.c`: Older deposits
- [ ] Test `LED-037.a`: The picker
- [ ] Test `LED-037.b`: A move is listed once
- [ ] Test `LED-024.a`: update the list of allowed changes
- [ ] Main prototype canvas and `docs/design/prototype/`
- [ ] Money API and screen: grouped picker, summary, the three sheets, English and Dutch texts
- [ ] Synthetic world: a savings and an investment account
- [ ] Gallery page and `docs/ui.md`

## 5. Finish
- [ ] `docs/integrations.md`, `site/docs/banks.md`, `docs/design/screens.md`
- [ ] Changelog fragment `changelog.d/savings-and-investments.md`
- [ ] Run `uv run python -m tools.gate`; every gate passes
