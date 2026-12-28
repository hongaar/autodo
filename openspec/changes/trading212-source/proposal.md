# Trading 212 as a source

Issue: #604. Lane: full (money, a new capability, a new outbound host, a secret).

## Why
An investment account has no open banking connection, so its value would have to be typed in by hand. Trading 212 has
an official API with keys that can be read-only. It gives the total value, the money put in and taken out, and the
dividends and interest.

## What Changes
- **Trading 212 in the Connect a bank list.** The user makes a key in the Trading 212 app and pastes the key and its
  secret. autodo checks both, and each permission it needs, before it stores anything.
- **Fetched every night and with Fetch now**: the total value (investments and cash), deposits, withdrawals,
  dividends and interest. The first fetch reads the whole history.
- **Change the key keeps the connection**, for Revolut Business too. It made a second connection before.
- **Read-only, by construction**: only three `GET` requests to one host can leave the adapter. An order never can, even
  with a key that would allow it.

Built on accounts without an IBAN and the kind `investments` (#601: LED-033 to LED-036, CAT-006, CAT-007), which say how
Money shows and counts them.

Not part of this: each stock apart, orders, practice accounts, CFD accounts, and Trading 212's CSV reports.

## Scenario IDs
Added, `sources/trading212`: ST2-001.a, ST2-001.b, ST2-001.c, ST2-002.a, ST2-002.b, ST2-002.c, ST2-003.a,
ST2-004.a, ST2-004.b.

Added, `platform/connections`: CON-026.a.

Changed, `platform/connections`: CON-023.b, CON-025.a. CON-023 and CON-025 get new text; CON-023.a stays as it is.

Removed: none.

## Constitution
- P2, P3: read-only. The key is made without order permissions, and the client lets out only the declared methods and
  paths, proven by a contract test. Nothing buys, sells or moves money.
- P4: every fetch keeps the raw answers; each entry has Trading 212's own reference, so nothing is added twice.
- P5: nothing goes to an AI model.
- P6: only the adapter knows Trading 212; core sees a bank source.
- P10: amounts are read as decimals and stored in minor units with their currency.

It violates none. **New outbound host: `live.trading212.com`. No new LLM egress.**
