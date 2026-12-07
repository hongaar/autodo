## Context

Transactions are items of kind `transaction` (LED-008), and invoices and receipts are items of kind
`document` with an amount, a currency, a date and a counterparty (ARC-001). Links between items are typed and
checked, can be `proposed` or `confirmed`, and a module can register a deterministic matcher that confirms
them (LNK-001 to LNK-003). Reconciliation uses that model and adds no edge table of its own.

## Decisions

### A `pays` link from the transaction to the document
The link reads naturally ("transaction pays invoice"), and the archive already links outward from documents
(`filed_from`, `supersedes`). Many-to-many is allowed, which covers instalments and one transfer that pays
two invoices. Automatic matching proposes only 1:1 pairs on exact amounts. Partial and combined payments
are linked by hand. The link type check (LNK-001) is extended with an optional per-type check function. The
`pays` type uses it to refuse a non-invoice document or a currency mismatch (REC-001). Core stays generic: the
function is supplied by the module.

### Candidates are deterministic and strict
The rule is the same scope, the same currency, the same absolute amount, a booking date from 30 days before to
120 days after the document date, both sides still unpaid, and the pair not dismissed. Alternatives considered:
- **Fuzzy amounts or FX conversion**: rejected. It would need rates (P10 requires storing them) and gives
  false positives. Out of scope.
- **An LLM workload ranking candidates**: rejected for now. It sends transaction and invoice data out (P5)
  for little gain over exact amounts. It can come later as a workload with a redaction profile.
- **Invoice number in the remittance text**: the archive does not extract invoice numbers yet. Filed as a
  backlog follow-up. It would become a second, stronger matcher.

Both signs are matched, because the archive does not record whether an invoice was sent or received. The
counterparty check in the matcher keeps a sales invoice paid by its customer from being confused with an
unrelated debit.

### Confirmation by the `reconciliation.unique` matcher
A link is confirmed without a user only when the pair is the only candidate of both ends and the
counterparty names agree. The owner asked for sane, somewhat fuzzy defaults, so the fuzziness is in the names,
not in the amounts. Names are normalised (casefold, accents folded, punctuation dropped, legal-form words such
as `bv`, `nv`, `vof`, `ltd`, `gmbh` and `inc` dropped). They agree when one name's words are a subset of the
other's in any order (`Plumbing Example` against `EXAMPLE PLUMBING B.V.`), or when one name without spaces
contains the other (`EXAMPLEPLUMBING` against `Example Plumbing`). Everything else is `proposed`.

Amounts stay exact. A different amount is usually a different invoice or a partial payment. A tolerance would
mostly add false candidates, such as bank fees or a neighbouring invoice. Partial and combined payments are
linked by hand (REC-009). An amount tolerance for proposals only is a possible follow-up. The
whole run is one undoable action, so a wrong confirmation is undone from the log, or the link is removed on
the item page.

### One action per run, none when there is nothing to do
`reconciliation.match` takes `transactions` and/or `documents` (item ids) or a `scope` sweep. The service
computes the candidates first, outside the tool's session, and requests the tool only when there are any. That
keeps the action log free of empty runs after every import (REC-004.b). The tool recomputes the candidates
inside its own session, so what it links is consistent with the store at that moment. Its result lists the
link ids it created. The inverse removes them.

### Triggering without coupling
The ledger and archive services don't import reconciliation. The instance passes the reconciliation
service a hook (`after_import(item_ids)`, `after_filing(item_id)`) that the ledger and archive services call
after their tool has run, outside its session. With the module off in the scope, the hook does nothing.

### Dismissed pairs
Dismissing removes the proposed link through `link.remove` (so it is undoable and audited), and records the
pair in a small table `reconciliation_dismissed (transaction_item, document_item, by, at)`. Candidates skip
dismissed pairs. Undoing the dismissal deletes the row again.

### Status
The status is computed when it is read: sum `abs(amount_minor)` over live transactions with a confirmed `pays`
link to the document, all in the document's currency (REC-001 guarantees that). It is `open` at 0, `partly
paid` below the amount, and `paid` at or above it. Removed items (`deleted_at` set) are skipped, so undoing an
import reopens the invoice (REC-006.b) without touching the links. A redo or re-import restores the item and
its links count again.

## Ports and adapters

No new port and no adapter. Matching lives in `core/reconciliation` (pure functions over small dataclasses),
the store queries in the SQLite adapter, and the pages in the web adapter. Nothing leaves the machine.

## Risks

- **A false automatic confirmation** (two unrelated payments of the same amount to the same counterparty): it
  is undoable, and the matcher requires uniqueness on both ends.
- **Large sweeps**: a scope sweep compares open documents with unpaid transactions in a 150-day window per
  document, using an index on amount. That is fine at household and small-business volumes.
