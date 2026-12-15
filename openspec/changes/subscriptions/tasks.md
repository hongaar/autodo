## 1. Spec and registry
- [ ] 1.1 Register `finance/subscriptions` (SUB, #14) in docs/capabilities.md
## 2. Backend
- [ ] 2.1 Core rules: grouping key, cadence, steady interval, amount band, price rise (tests SUB-002.a–d, SUB-006.a)
- [ ] 2.2 Store and item kind `subscription`, `about` links (SUB-001.a)
- [ ] 2.3 Run after import and daily, idempotent (SUB-002.d)
- [ ] 2.4 Contracts join (SUB-003.a)
- [ ] 2.5 Date facts with deadline rules for plans that are not monthly; first-found todo (SUB-004.a–c, SUB-005.a)
- [ ] 2.6 Price-rise question (SUB-006.b)
- [ ] 2.7 Tools dismiss, stop, set_dates with undo (SUB-007.a–c)
- [ ] 2.8 Money API: list, sheet, answers; contract and LED-024 check (SUB-008.a, SUB-009.a, SUB-010.a, LED-024.a)
## 3. Frontend
- [ ] 3.1 Money: the sentence, Comes back, payment rows (e2e SUB-008.a)
- [ ] 3.1b Money: the account picker above In and out, accounts list gone (e2e LED-022.a)
- [ ] 3.2 The subscription sheet with its answers and dates (e2e SUB-009.a)
- [ ] 3.3 Gallery rows; docs/redesign/screens.md and docs/ui.md
## 4. Prototype
- [ ] 4.1 Main canvas Money and Today boards from docs/redesign/prototype
## 5. Gate
- [ ] 5.1 `uv run python -m tools.gate`, every gate passes
