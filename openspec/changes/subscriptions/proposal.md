## Why
Money shows what came in and went out, but not what keeps going out. People lose track of subscriptions and
contracts that renew on their own, find out about a price rise only when they read a statement, and miss the
last day to cancel. Issue #14.

## What Changes
- New capability `finance/subscriptions` (prefix `SUB`): what comes back, found in bank payments without AI,
  joined by filed contracts, with Renews on and Cancel by dates, `about` links to subjects (ADR 0011), and
  what the person can say about each one.
- Money gets a fifth sentence (what goes out every month on things that come back), a `Comes back` list, and a
  subscription opened in a sheet. A payment row that belongs to one says so.
- Todos: a plan that is not monthly gets a deadline todo before its Cancel by date (else its Renews on date).
  Every subscription gets one todo when it is first found. Monthly plans get no other todos.
- A price rise asks once on Today whether to keep it.
- The accounts list becomes an account picker, a pill on the In and out heading (LED-022), so the link
  between an account and its payments is plain; Comes back takes the top of the right column, and the line
  that autodo can only look moves under the Money title.
- `LED-024` (Money never pays) now also allows the subscription answers (Not a subscription, It has stopped,
  the dates, Undo). Money still never reaches a bank, and autodo never cancels anything.

Scenario IDs added: SUB-001.a, SUB-002.a–d, SUB-003.a, SUB-004.a–c, SUB-005.a, SUB-006.a–b, SUB-007.a–c,
SUB-008.a, SUB-009.a, SUB-010.a. Modified: LED-022.a, LED-024.a. Removed: none.

## Capabilities
- New: `finance/subscriptions` (SUB), registered in docs/capabilities.md.
- Modified: `ledger/accounts-ledger` (LED-022, LED-024).

## Constitution
- P3/P7 (never move money, irreversible effects): nothing here reaches a bank or a counterparty. Cancelling is
  left to the person; autodo only reminds.
- P2/P5 (privacy, identifiers): detection runs on the machine without a model. No new outbound host and no new
  LLM egress. Counterparty IBANs used for grouping are never put into a prompt.
- P10 (money as integer minor units): amounts and the monthly figure are minor units per currency; a monthly
  figure is shown per currency, never summed across currencies.
- P11 (no behaviour tied to names): nothing depends on a scope's, subject kind's or counterparty's name.
- P16 (accountable autonomy): every answer is a logged action with Undo; todos go through the executor.
Violates none.

## Impact
- Backend: a `subscriptions` module (core rules + store), run after every statement import and daily; the
  Money API gains the list, the sheet and four answers. No new adapter or port.
- Frontend: Money (sentence, Comes back, the sheet, the account picker), gallery rows. Today needs no change: the price-rise card is
  an open question (CHT-006) and the todos are ordinary todos.
- Data: a new `subscription` table, edited in place (no migration path before v1.0.0).
