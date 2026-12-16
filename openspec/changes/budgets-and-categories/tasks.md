## 1. Prototype
- [x] 1.1 Money boards: the sentence and its category rows, the category chip and summary, the limit editor, the payment's Category part (draft canvas)
- [ ] 1.2 Main prototype canvas updated after approval

## 2. Categories
- [ ] 2.1 Tables `category`, `category_rule`, `budget_limit`; transaction category and source; fixed list at setup (CAT-001.a–b)
- [ ] 2.2 Rules in core: own account, rule, plan kind, income (CAT-002.a–d)
- [ ] 2.3 `ledger.categorise` workload, batch after import, new names, no model (CAT-003.a–c), eval cases
- [ ] 2.4 Tools `category.set` and `category.add` with Undo (CAT-004.a–b)

## 3. Budgets and Money
- [ ] 3.1 Spending per category this month and usual (BUD-001.a–b)
- [ ] 3.2 `budget.set_limit` with Undo, left and over (BUD-002.a–b)
- [ ] 3.3 The sentence and Money only (BUD-003.a–b)
- [ ] 3.4 Money API: category on payments, narrowing (LED-019.c)
- [ ] 3.5 Money screen: sentence rows, chip, summary, limit editor (BUD-004.a, LED-022.b); payment sheet Category part (LED-023.c); gallery
- [ ] 3.6 Synthetic world: categorised payments, a new category, two limits

## 4. Finish
- [ ] 4.1 Round-trip seed rows for the new tables
- [ ] 4.2 `uv run python -m tools.gate`, every gate passes
