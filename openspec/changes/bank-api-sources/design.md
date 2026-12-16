## Context

Statement sources (`ports/statements.py`, CAMT.053 and MT940) turn a file into `Statement`s that the ledger
imports with idempotency, tracing and the balance check (LED-010 to LED-012). This change adds two sources that
fetch from a bank instead of reading a file. Research (16 Dec 2026, vendors' own docs): Enable Banking's free
restricted mode lets a private person register their own application with only a public key; consent lasts at
most 180 days and banks allow about four background fetches a day. Revolut Business now issues API keys with
chosen read permissions (the certificate and OAuth flow is deprecated). Wise's personal tokens can no longer read
EU and UK statements, and Enable Banking lists Wise as a bank, so Wise needs no adapter of its own.

## Goals / Non-Goals

Goals: nightly read-only fetches into the existing ledger, one account per IBAN whatever the source, provably no
write to any bank. Non-goals: pending transactions, card details, payments of any kind, a Wise adapter, other
aggregators, banks outside Enable Banking's list (they stay on statement files).

## Decisions

- **Ports and adapters.** A new port `BankSource` beside `StatementSource`: `accounts()`, `fetch(account,
  since) -> Fetch` where `Fetch` holds the bank's raw answers (bytes), the booked entries (the existing `Entry`)
  and the booked balance with its date. Adapters: `adapters/banks/enable_banking.py` and
  `adapters/banks/revolut_business.py`, each declaring its host and the effect class `read`. Core
  (`core/ledger`, a new `core/banks.py` for connections, consent and the fetch job) imports neither (import-linter,
  P6).
- **A fetch is a statement.** `core/banks` turns a `Fetch` into a `Statement` whose opening balance is the
  account's ledger balance before the fetch (on the first fetch: the bank's balance minus the fetched entries) and
  whose closing balance is the bank's. The ledger imports it through the same path as a file, so LED-012's check is
  LED-029's, and the raw object is the bank's answers as one JSON document (LED-027).
- **Matching across sources (LED-028).** Today an entry's identity is the bank reference or a per-file
  fingerprint. Fetched entries carry the bank's transaction id. Before adding an entry from one source, the import
  looks in the same account for an entry from another source with the same bank reference, else the same booking
  date, amount and counterparty IBAN, counting identical ones on one day apart. Found: the entry gets the second
  source in its trace, nothing is added.
- **Enable Banking requests** are signed JWTs (RS256, `kid` = application id) made with the private key from the
  vault. Allowed calls: `GET /aspsps`, `POST /auth`, `POST /sessions`, `GET /accounts/<uid>/{details,balances,
  transactions}`, `GET /sessions/<id>`, `DELETE /sessions/<id>`. The client refuses anything else before sending.
  The `state` of `/auth` is a random value kept 30 minutes.
- **Revolut Business** sends `Authorization: Bearer <key>` to `GET /api/1.0/accounts`, `GET
  /api/1.0/accounts/<id>/bank-details` and `GET /api/1.0/transactions`. The client refuses any non-`GET`.
- **Renewal** is a deadline like an ID paper's (IDD-001): the consent end is stored on the connection and the daily
  deadline check makes the todo 14 days before.
- **Job.** `bank-fetch` is due only between 02:00 and 06:00 local time, with a 12-hour interval,
  so it runs once a night (one request series per account, well within ~4 a day), and on Fetch now. A fetch that fails leaves the connection `Needs you` and the job run failed (JOB-004).

## Data that leaves the machine

To `api.enablebanking.com`: signed requests naming the chosen bank and the account ids Enable Banking gave. To
`b2b.revolut.com`: the key and account ids. Nothing autodo stores is sent. Bank data is never sent to a model by
this change.

## Risks / Trade-offs

- Enable Banking's free mode is for personal use; business accounts are "evaluation only" in its terms: shown as
  a warning, owner's choice.
- Bank answers differ per bank (missing counterparty IBAN, references). Matching falls back to date and amount
  only when the counterparty IBAN is missing on both sides; tests cover both.
- The return address must reach autodo from the browser that signed in; the pasted-address path covers the rest.
