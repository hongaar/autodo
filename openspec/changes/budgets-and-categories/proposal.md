## Why
People want to know where their money goes each month, and some want a limit on a few kinds of spending. A bank's
app sorts payments, but only for that bank. autodo sees every account and already knows the bills, papers and
plans that come back, so it can answer "where did the money go this month?" in one sentence without asking the
user anything. Issue #22.

## What Changes
- Every payment gets a category. Categories are data: an instance starts with a fixed list (Housing, Energy and
  water, Phone and internet, Groceries, Eating out, Transport, Insurance, Health, Children, Shopping, Leisure,
  Taxes, Gifts and giving, Office and supplies, Software and services, Other), plus Income and Between your
  accounts, which never count as spending. A new category can join the list: the user adds one, or the AI model
  names one when nothing fits. A new one is marked `New` in the month it was made.
- Rules first, no model: a move between two of the user's own accounts, the user's earlier choice for the same
  counterparty, a plan in Comes back of kind energy, phone, internet or insurance (SUB-011), and money in. Only
  the rest goes to the AI model, in one batch per statement import, as a new workload `ledger.categorise`.
- Changing a payment's category changes it for every payment to that counterparty, earlier ones too, and
  remembers the choice. Logged, with Undo.
- Money gets a sentence: what went out this calendar month, most of it on which categories, and the limit
  furthest over (else the one closest to it). `How so?` lists every category with its amount and what is usual
  (the average of the three months before) or its limit. Pressing a category narrows In and out to it and shows
  its figure, what is usual and its limit, with `Set a monthly limit` / `Change the limit`.
- Limits are optional, per category and area, per calendar month. Going over shows only on Money: no todo, no
  card on Today, no notice.
- Every area is categorised alike. The books (VAT, the administrator export) don't use categories yet.

Scenario IDs added: CAT-001.a–b, CAT-002.a–d, CAT-003.a–c, CAT-004.a–b, BUD-001.a–b, BUD-002.a–b, BUD-003.a–b,
BUD-004.a, LED-019.c, LED-022.b, LED-023.c.
Modified: LED-019, LED-022, LED-023 (their existing scenarios unchanged).
Removed: none.

## Capabilities
- New: `finance/categorisation` (CAT) and `finance/budgeting` (BUD), both reserved in `docs/capabilities.md`.
- Modified: `ledger/accounts-ledger` (LED-019, LED-022, LED-023).
- `finance/subscriptions` is only read (a plan's kind); Comes back and the plan sheet don't change.

## Constitution
- P5: **new LLM egress**: the `ledger.categorise` workload sends, for each payment the rules can't place, its
  counterparty name and the bank's description, through identifier redaction and the name finder (people's
  names, addresses, email addresses and amounts hidden; shop and company names go out), to the one chosen AI
  model. No new outbound host. Without a model, payments stay `Not sorted yet`.
- P3/P7: Money still only looks; a limit never blocks or moves anything.
- P10: amounts and limits are integer minor units with their currency; currencies are never added up.
- P11 / ADR 0014: categories are data; nothing is tied to an area's or a category's name, and no country rules.
- P16: `category.set` and `budget.set_limit` are logged actions with Undo; the model's choices are logged with
  their reason.
Violates none.

## Impact
- Backend: categories, category rules and limits tables, and a category on each transaction (edited in place,
  no migration path before v1.0.0); a categorising service after each import; the `ledger.categorise` workload
  with its eval cases; tools `category.set`, `category.add` and `budget.set_limit`; the Money API's sentence,
  category rows and narrowing.
- Frontend: Money's sentence and its category rows, the category chip and summary on In and out, the limit
  editor, the payment sheet's Category part; gallery; the synthetic world gets categorised payments and limits.
- Prototype: Money boards.
