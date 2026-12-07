## Context

Documents (ARC-001) hold one total amount. Transactions (LED) and `pays` links (REC) tell what was paid. A
Dutch BTW return needs, per invoice: sale or purchase, rate, net, VAT, and whether VAT was reverse-charged or
crossed a border. This change adds that per-document breakdown and builds the return from it. It doesn't file
it (P3, config: "autodo does pre-bookkeeping only").

## Goals / Non-Goals

**Goals:** a return per filing scope and period that a person can check line by line and copy into the
Belastingdienst's form or hand to the administrator. Every figure traces to its documents.

**Non-goals:** filing, cash basis, deciding whether the small business scheme applies, corrections of earlier periods, non-`EUR` documents,
locking a filed return, the Exact Online export (ACX), deadlines for the filing date. Each becomes a backlog
issue.

## Decisions

### D1 Filing scopes follow the module list
`vat` is a module (SCP-004). The scope whose *own* list enables it files a return, and it covers every
descendant inheriting that list (`EnabledModules.from_scope` already says where a list comes from). That
avoids double counting when a child inherits `vat`, and gives P11's "aggregated views say which scopes they
include" for free. Alternative rejected: a return per scope that has `vat` effective. A BV with sub-scopes
would then get several partial returns.

### D2 VAT lines live in the `vat` module, not on the document
A table `vat_lines(document_id, position, rate_bp, kind, net, vat)` plus `vat_documents(document_id, direction,
needs_review)`, owned by the `vat` module. The rate is stored in basis points (`2100`, `900`, `0`, `600`, …), an
integer, so it's free of floats. 21% and 9% map to 1a and 1b, and any other rate above zero to 1c. Kind ×
direction × rate maps to rubrieken in one pure table in `core/vat`. Per-period entries for 1d and 5d are a
table `vat_entries(scope_id, period, rubriek, net, vat, actor, at)`; the latest entry counts, and all of them
stay for the audit trail.

### D3 VAT lines come from `document.extract_fields` (owner's answer Q1 = b)
One model call per document. The workload already receives the scope's effective context (`archive.py` sends
`scope_context`), so it can tell "we sold" from "we bought". ARC-003 now says so, and ARC-013 adds the direction
and lines to its answer. The archive keeps the extracted direction and lines with the document's extraction
record, and knows nothing about returns. After filing, the `vat` module's hook stores them with `vat.set_lines`
when the scope files a return and the answer was confident and consistent, and otherwise marks the document
`needs review`. The archive stays free of VAT rules: the hook runs where reconciliation already hooks into
filing. Trade-off: every document's answer now carries VAT fields, household documents included. Those are
simply never stored.

### D4 Every store goes through `vat.set_lines`
Assistant and user writes both go through the tool. The action log gets an undo (restore the previous lines),
and the consistency check (VAT-007) sits in one place. Refusals are plain `ActionRefused` reasons, as in
`reconciliation`.

### D5 Arithmetic
All in integer minor units:
- self-assessed VAT is `round_half_away(net × rate_bp / 10000)`
- whole euros are `floor(cents / 100)` for 1a to 4b and `ceil(cents / 100)` for 5b, using Python integer
  floor division, so negative credit notes also round in the filer's favour
- 5d rounds up and is capped to `[0, 5c]`
- 5a is the sum of the whole-euro VAT figures, as the form computes it, and 5g is 5c minus 5d

Hypothesis tests cover the rounding, the checks and the sums (P10).

### D6 Invoice basis
A document counts in the period of its date. The ledger is used for completeness: unlinked transactions in
the period, listed as warnings (VAT-012). Cash basis would date by payment and is a follow-up.

### D7 Explanation is data, rendered
`core/vat` returns, per rubriek, the label, the exact sums, the rounding and a list of contributions (document
id, date, counterparty, net, VAT, an optional computation). The page and the CSV render the same structure, so
"contributions add up to the line" is one property, tested once.

## Ports and adapters
No new port or adapter. `core/vat` is pure and imports nothing from adapters (import-linter). `vat.py` wires
it to the store, the archive and the ledger through the existing services, like `reconciliation.py`.

## Data leaving the machine
Nothing new. `document.extract_fields` gets the same input as before and returns more fields, through the LLM
gateway under its policy, redacted (RED, LLM). The return and the CSV never leave the instance by autodo's
doing.

## Risks / Trade-offs
- **Wrong direction from the model** puts a purchase in 1a. Mitigation: the confidence threshold, the
  consistency check, the explanation listing each document, and editing on the document's page.
- **Rates change** (for example 9% in a future year). Mitigation: the mapping of 21% and 9% to 1a and 1b is in
  one place, and any other rate falls into 1c rather than being lost.
- **The small business scheme**: since 2020 a business in the KOR is exempt and files no returns. 5d is kept as
  an entered amount for the cases where it still applies, and autodo never computes it.
- **Rubriek numbers** follow the current form (1a to 5c). A form change is a spec change.

## Migration
New tables only. Existing invoices in filing scopes start without lines and show as "needs attention" in
their period's return until extracted or entered. Running extraction over documents filed before the change
is a follow-up.
