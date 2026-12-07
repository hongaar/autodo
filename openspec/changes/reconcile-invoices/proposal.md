## Why

Step 7 (#4) brings finance back as modules. The ledger (`ledger-camt053`, `ledger-mt940`) holds the bank
transactions, and the archive holds the invoices and receipts, but nothing ties the two together, so autodo
cannot tell which invoices are still open. BTW preparation, the next deliverable, also needs to know which
invoice a payment belongs to. This change matches them through the existing links model (ADR 0011).

## What Changes

- New capability `accounting/reconciliation` [REC], taken from the reserved list in `docs/capabilities.md`
  and registered for step 7.
- A `reconciliation` module that declares the link type `pays` (transaction → invoice or receipt) and the
  matcher `reconciliation.unique` (LNK-003).
- A deterministic tool `reconciliation.match` (`internal`, `act_with_undo`). The assistant runs it after each
  ledger import and after each filing of an invoice or receipt, and a user can run it per scope. A pair is a
  candidate on the exact amount, the currency, the date window and the scope. A pair that is unique on both
  sides with agreeing counterparties is confirmed; any other pair is proposed.
- A payment status per invoice and receipt (`open`, `partly paid`, `paid`), shown on the document and
  transaction pages, with an `open` filter on the documents page.
- A reconciliation page per scope: confirm or dismiss proposals (a dismissed pair is never proposed again),
  list open invoices, and find matches. On a transaction's page, a user can link it to an invoice by hand.
- No model call. Invoice numbers and payment references are not matched yet: the archive doesn't extract
  them (follow-up backlog item).

## Capabilities

### New Capabilities
- `accounting/reconciliation`: invoices and receipts matched to bank transactions with `pays` links, their
  payment status, and the review page.

### Modified Capabilities
None. The ledger and archive specs are unchanged. Their pages gain the links and the status through REC-004.

## Scenario IDs

| ID | Status |
|---|---|
| REC-001.a | added |
| REC-002.a, REC-002.b | added |
| REC-003.a | added |
| REC-004.a, REC-004.b, REC-004.c | added |
| REC-005.a, REC-005.b, REC-005.c, REC-005.d, REC-005.e | added |
| REC-006.a, REC-006.b, REC-006.c | added |
| REC-007.a, REC-007.b | added |
| REC-008.a, REC-008.b | added |
| REC-009.a | added |

No scenario is modified or removed.

## Constitution check

- **P3 No money movement**: matching only reads the ledger and archive and writes links. No external effect
  and no new adapter.
- **P4 Auditable**: every link records its actor (the assistant, or the user) and, when confirmed by the
  matcher, the matcher's name. Each run is an action in the log.
- **P10 Money correctness**: amounts are compared and summed as integer minor units in one currency, with no
  FX and no floats. The status sums have a property-based test.
- **P11 Scopes are data**: automatic matching stays inside one scope. Linking by hand may cross scopes, as
  links already do (LNK-002.a). No behaviour depends on a scope's name.
- **P16 Accountable autonomy**: `reconciliation.match` is logged with its reason, can be undone, and its level
  is set per scope like any tool. At `suggest`, a run waits for approval.
- **P5 LLM use**: none. **New outbound host**: none.

No principle is violated.

## Impact

- New: `src/autodo/reconciliation.py` (service, module, tool, matcher), a core matching function under
  `src/autodo/core/reconciliation/`, a migration for dismissed pairs, the web page and templates.
- Touched: the ledger and archive services, which hand new items to reconciliation after an import or a
  filing; the transaction and document pages; the documents filter; `docs/capabilities.md`.
