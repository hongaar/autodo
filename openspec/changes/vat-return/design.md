## Context

Documents (ARC-001) hold one total amount. Transactions (LED) and `pays` links (REC) tell what was paid. A
Dutch BTW return needs, per invoice: sale or purchase, rate, net, VAT, and whether VAT was reverse-charged or
crossed a border. This change adds that per-document breakdown and builds the return from it. It doesn't file
it (P3, config: "autodo does pre-bookkeeping only").

## Goals / Non-Goals

**Goals:** a return per filing scope and period that a person can check line by line and copy into the
Belastingdienst's form or hand to the administrator. Every figure traces to its documents.

**Non-goals:** filing, cash basis, KOR (5d), 1c and 1d, corrections of earlier periods, non-`EUR` documents,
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
A table `vat_lines(document_id, position, rate, kind, net, vat)` plus `vat_documents(document_id, direction,
needs_review)` owned by the `vat` module. `documents/archive` stays unchanged. The rate is an enum (`21`, `9`,
`0`) rather than free basis points, so a typo can't invent a rate. A rate change by law becomes a spec change.
Kind × direction maps to rubrieken in one pure table in `core/vat`.

### D3 A separate workload, `vat.extract_lines`
It isn't folded into `document.extract_fields` (ARC-003):
- it only runs for invoices and receipts in filing scopes, so household documents never pay for it
- it needs the scope's effective context, to tell "we sold" from "we bought"
- its eval set and policy can be tuned on their own

The cost is a second model call per business invoice. It uses the profile `identifiers_and_entities` with
the default policy, so redaction (RED) applies as it does for extraction. No new host.

### D4 Every store goes through `vat.set_lines`
Assistant and user writes both go through the tool. The action log gets an undo (restore the previous lines),
and the consistency check (VAT-007) sits in one place. Refusals are plain `ActionRefused` reasons, as in
`reconciliation`.

### D5 Arithmetic
All in integer minor units:
- self-assessed VAT is `round_half_away(net × rate / 100)`
- whole euros are `floor(cents / 100)` for 1a to 4b and `ceil(cents / 100)` for 5b, using Python integer
  floor division, so negative credit notes also round in the filer's favour
- 5a is the sum of the whole-euro VAT figures, as the form computes it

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
Only `vat.extract_lines` input: the document's text, fields and the scope's effective context. It goes through
the LLM gateway under the workload's policy, redacted (RED, LLM). The return and the CSV never leave the
instance by autodo's doing.

## Risks / Trade-offs
- **Wrong direction from the model** puts a purchase in 1a. Mitigation: the confidence threshold, the
  consistency check, the explanation listing each document, and editing on the document's page.
- **Rates change** (for example 9% in a future year). Mitigation: rates are an enum in one place, and a
  change is a spec change.
- **Rubriek numbers** follow the current form (1a to 5c). A form change is a spec change.

## Migration
New tables only. Existing invoices in filing scopes start without lines and show as "needs attention" in
their period's return until extracted or entered. Running extraction over documents filed before the change
is a follow-up.
