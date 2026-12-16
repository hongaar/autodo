## Why

Money only knows what the person hands it as statement files (CAMT.053, MT940), so it is always days or weeks
behind and needs a download from every bank, every month. Most European banks can now be read directly through a
licensed account-information provider. autodo should fetch booked payments from the bank every night, read-only,
without ever being able to move money.

## What Changes

- **New capability `sources/enable-banking` (SEB).** Enable Banking is a licensed account-information provider
  that reaches most European banks, Wise among them. The person registers a free application of their own
  ("restricted mode", personal use) once: autodo makes the key pair, keeps the private half in the vault and gives
  them the public key to upload. Then each bank is one sign-in at the bank (SCA). The permission lasts at most
  180 days; a card on Today comes 14 days before it ends, and Renew is the same sign-in again.
- **New capability `sources/revolut-business` (SRB).** Revolut Business is read with a read-only API key the
  person makes in Revolut's API Console.
- **Fetching** (both sources): every night, plus Fetch now. Only booked payments; pending ones wait until they are
  booked. Each fetch is an import like a statement file: kept as a raw object, an import batch, every payment
  traceable to what the bank sent, never added twice, and refused when the balance does not add up.
- **One account, two sources.** An account the person also gives statement files for (same IBAN and currency) is
  one account, and a payment in both is kept once.
- **Connect a bank** opens one list of banks (Enable Banking's and Revolut Business alike, the provider not named); each account found can be put in an area or left out.
- **Connections > Bank** lists bank connections, their accounts and areas, the last fetch and when the permission
  ends, with Connect a bank, Fetch now, Change and Remove. Money's account line says where its payments come from.
- **Read-only, provably.** The adapters send only reads (and Enable Banking's own calls to start, open and close a
  permission to read). Contract tests fail on any other method or path.
- A failed `bank-fetch` run is a problem on Today whose fix opens Connections.

Wise's own API is not used: Wise no longer lets a personal token read statements for EU and UK profiles. Wise is
read through Enable Banking instead.

## Constitution

- **P1** New outbound hosts, each declared by its connection (CON-002): `api.enablebanking.com` and
  `b2b.revolut.com`. Bank sign-in happens in the person's own browser at their bank, not through autodo.
- **P3** Account information only. No payment, transfer or any other write is possible: Enable Banking is asked
  for account-information access only, Revolut's key has read permissions only, and both adapters' contract tests
  prove they send only reads. The effect class of both adapters is `read`.
- **P4** Every fetch keeps the bank's answers as a raw object with its import batch and adapter version.
- **P5** No LLM egress is added. Bank data is not sent to any model by this change.
- **P6** Both are adapters behind the existing statement-source port; core imports neither.
- **P10** Amounts in integer minor units, read from the banks' decimal text.
- **P11** Each account belongs to the area the person picks for it.
- **P14** Set up entirely in the app, with guided steps.

Violates none.

## Scenarios

Added: SEB-001.a–b, SEB-002.a–c, SEB-003.a–c, SEB-004.a, SEB-005.a–c, SEB-006.a, SEB-007.a–b; SRB-001.a–b,
SRB-002.a, SRB-003.a; CON-023.a–b, CON-024.a, CON-025.a; LED-027.a–b, LED-028.a–b, LED-029.a–b, LED-030.a.
Modified: JOB-004 (adds JOB-004.d); CFG-011 (CFG-011.g: no bank yet offers Connect a bank).
Removed: none.

## Impact

- New adapters `backend/autodo/adapters/enable_banking.py` and `revolut_business.py`, a `bank-fetch` job, the
  `/api/office/connections/bank` endpoints and the return address under them.
- Stored schema: a new migration adds bank connections (kind, settings, credentials in the vault, consent end,
  last fetch) and their accounts. It lands after v1.0.0, so existing data stays: the migration only adds tables.
- Frontend: Connections > Bank, the Connect a bank sheet, Money's account line, the gallery.
