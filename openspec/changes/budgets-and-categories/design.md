## Context
Money (LED-016..026) shows sentences, Comes back (SUB-008) and In and out. There are no categories on
transactions yet. Subscriptions (SUB) already group payments by counterparty without a model, and a plan carries
a kind (SUB-011).

## Decisions
- **Categories are data.** A `category` table: name, `origin` (`fixed`, `model`, `user`), whether it counts as
  spending, and when it was made. The fixed list is written when an instance is set up, like the default area.
  Names are shown through the app's texts for `fixed` ones (translated), and as stored for the others.
- **A transaction's category** is a column with its source (`own`, `rule`, `plan`, `income`, `model`, `user`,
  `none`). A `category_rule` maps a counterparty key (IBAN, else the name as SUB-002 normalises it) to a
  category; `category.set` writes it.
- **Order** (core, pure functions in `core/categories.py`): own account → rule → plan kind → money in → model.
  The plan kind map is data in core: `energy` → Energy and water, `phone` and `internet` → Phone and internet,
  `insurance` → Insurance.
- **The model** (`ledger.categorise`, through `ports.llm` and the redaction pipeline of ADR 0020): one request
  per import with up to 50 payments, each counterparty name and description, plus the list of category names.
  The answer is JSON, one name per payment; a name not on the list (at most 40 characters) becomes a new
  category with origin `model`. An unusable answer leaves `none`. Eval file
  `backend/autodo/llm_evals/ledger.categorise.json`, synthetic cases only.
- **Limits**: `budget_limit` (area, category, amount minor, currency). Spending and limits are calendar months
  in the instance's time zone; "usual" is the mean of the three months before with any spending in that category.
- **Money API**: the `spent` sentence (total, top two categories, one limit clause) with its rows; the payment
  list takes `category`; a payment carries its category and source. The frontend words the sentence (as for
  the other sentences) from figures, not from backend text.
- Ports and adapters: no new port; core stays free of provider code. Only the LLM adapter talks out.

## Data leaving the machine
Only through the LLM adapter, for payments the rules can't place: counterparty name and the bank's description,
redacted (identifiers always; names, addresses, email addresses and amounts by the name finder when on).

## Risks
- A shop name can say more than expected (a clinic). Accepted by the owner (#22, question 3); the name finder
  setting still applies.
- New categories from the model could multiply. The prompt prefers the list; the user can move payments back.
