# finance/categorisation Specification

## Purpose

Every payment in one category: a fixed list to start with, which grows when a user or the AI model names a new one. Rules come first (between your own accounts, a remembered choice per counterparty, a plan's kind, money in); the rest goes to the chosen AI model in batches through the name finder (ADR 0020), or stays Not sorted yet without one. A user changes a payment's category, and with it every payment to that name, with Undo.

## Requirements

### Requirement: CAT-001 Categories are data
Categories SHALL be stored data, the same for every area. A new instance SHALL start with a fixed list of spending categories, and `Income` and `Between your accounts`, which do not count as spending. A user (`category.add`, logged, with Undo while empty) or the AI model (CAT-003) MAY add a spending category with a new name of at most 40 characters, ignoring case; it SHALL be marked new in the calendar month it was made.

#### Scenario: CAT-001.a A new instance
- **GIVEN** a new instance
- **WHEN** the categories are listed
- **THEN** the spending categories SHALL be `Housing`, `Energy and water`, `Phone and internet`, `Groceries`, `Eating out`, `Transport`, `Insurance`, `Health`, `Children`, `Shopping`, `Leisure`, `Taxes`, `Gifts and giving`, `Office and supplies`, `Software and services` and `Other`, with `Income` and `Between your accounts` apart, and none SHALL be marked new

#### Scenario: CAT-001.b A user adds one
- **GIVEN** a new instance on `2026-12-09`
- **WHEN** `alex` adds `Garden`, and then `garden`
- **THEN** `Garden` SHALL be listed and marked new, the second SHALL be refused, and on `2027-01-02` `Garden` SHALL no longer be marked new

### Requirement: CAT-002 Rules first, no model
After each statement import, each transaction of any area without a category SHALL get one, with its source, by the first rule that applies, without a model: to a payee (LED-031) with the IBAN of one of the user's own accounts (LED-008): `Between your accounts` (`own`); a remembered choice for the payee (CAT-004), by IBAN else by name as in SUB-002 (`rule`); a payment of a plan of kind `energy`, `phone`, `internet` or `insurance`: its matching category (`plan`); money in: `Income` (`income`).

#### Scenario: CAT-002.a Between your own accounts
- **GIVEN** a current account and a savings account with a generated `FAKE` IBAN each, and a payment of `-300.00` `EUR` from the current account to the savings account's IBAN
- **WHEN** the statement is imported
- **THEN** the payment SHALL be in `Between your accounts` with source `own`, and no model request SHALL have been made

#### Scenario: CAT-002.b A remembered choice
- **GIVEN** a remembered choice of `Groceries` for `Supermarkt Groen`
- **WHEN** a statement with a payment of `-58.12` `EUR` to `SUPERMARKT GROEN 12` is imported
- **THEN** the payment SHALL be in `Groceries` with source `rule`

#### Scenario: CAT-002.c A plan's kind
- **GIVEN** an active plan `Example Energy` of kind `energy`
- **WHEN** a statement with its monthly payment is imported
- **THEN** the payment SHALL be in `Energy and water` with source `plan`

#### Scenario: CAT-002.d Money in
- **GIVEN** a statement with an incoming payment of `2950.00` `EUR` from `Example Employer`
- **WHEN** it is imported
- **THEN** the payment SHALL be in `Income` with source `income`

#### Scenario: CAT-002.e A card payment is not between your own accounts
- **GIVEN** a card payment for which the bank gives no name and the account's own IBAN
- **WHEN** it is imported with no AI model connected
- **THEN** the payment SHALL be `Not sorted yet`

### Requirement: CAT-003 The AI model for the rest
Payments no rule placed SHALL go to the chosen AI model as the workload `ledger.categorise`, at most 50 a request, each with only its payee (LED-031) and the bank's description, with the spending category names, redacted as ADR 0020 says. A listed name in the answer SHALL place it (`model`); a new name SHALL add that category (CAT-001); a bad answer or no model SHALL leave it `Not sorted yet`, tried again after the next import. Each placement SHALL be logged with its reason.

#### Scenario: CAT-003.a One batch, redacted
- **GIVEN** the fake LLM adapter, and a statement with payments to `Example Pizzeria` and `J. de Vries`, the second with a generated `FAKE` IBAN in its description
- **WHEN** the statement is imported
- **THEN** one `ledger.categorise` request SHALL have been made, holding `Example Pizzeria` and neither `J. de Vries`, the IBAN nor any amount, and the payments SHALL be in the categories the fake model answered, with source `model`

#### Scenario: CAT-003.b A new category from the model
- **GIVEN** the fake LLM adapter answering `Pets` for a payment to `Example Vet`
- **WHEN** the statement is imported
- **THEN** a category `Pets` SHALL exist, marked new, and the payment SHALL be in it

#### Scenario: CAT-003.c No AI model
- **GIVEN** no AI model is connected
- **WHEN** a statement with a payment to `Example Pizzeria` is imported
- **THEN** the payment SHALL be `Not sorted yet`, and SHALL be placed after the next import once a model is connected

### Requirement: CAT-004 Changing a payment's category
A user SHALL be able to put a payment in another category, or in a new one (CAT-001), through the logged action `category.set`. It SHALL move every payment with the same counterparty (CAT-002), earlier ones too, with source `user`, and remember the choice for later payments. Undo SHALL put each payment back in its category before and forget the choice.

#### Scenario: CAT-004.a Every payment to the same name
- **GIVEN** three payments to `Supermarkt Groen` in `Groceries`
- **WHEN** `alex` puts one of them in `Eating out`
- **THEN** all three SHALL be in `Eating out` with source `user`, and a later payment to `Supermarkt Groen` SHALL be placed in `Eating out` with source `rule`

#### Scenario: CAT-004.b Undo
- **GIVEN** the change from CAT-004.a
- **WHEN** `alex` undoes it
- **THEN** the three payments SHALL be in `Groceries` again, and no choice SHALL be remembered for `Supermarkt Groen`

### Requirement: CAT-005 Wrongly between your own accounts
After each statement import and daily, a payment that a rule put in `Between your accounts` (`own`) only because the bank gave the IBAN of the account it is on (LED-031) SHALL be placed again by CAT-002 and CAT-003, or be `Not sorted yet`, logged with its reason. Any other payment there SHALL stay.

#### Scenario: CAT-005.a Placed again
- **GIVEN** the fake LLM adapter answering `Eating out` for `LUNCHROOM ABC`, a card payment to it kept in `Between your accounts` with source `own`, one a user put there, and a real payment to the user's savings account
- **WHEN** the daily check runs
- **THEN** the first SHALL be in `Eating out` with source `model`, and the other two SHALL stay where they were

### Requirement: CAT-006 Moves without an IBAN
Before the rule for money in (CAT-002), these SHALL be in `Between your accounts` (`own`) too, without a model:
- a deposit or withdrawal of an investment account, and money out of a savings account
- a pair on two accounts of the user, not both everyday: the same amount and currency, one out and one in, at most 3 days apart, neither fitting another
- a payment to or from a payee of an account by hand (NW-011).
A later import that completes a pair SHALL move a payment, unless a user placed it.

#### Scenario: CAT-006.a The other half comes later
- **GIVEN** a savings account without an IBAN with `300.00` `EUR` in on `2026-12-01`, placed in `Income`
- **WHEN** the current account is imported with `-300.00` `EUR` on `2026-11-30`, without a counterparty IBAN
- **THEN** both SHALL be in `Between your accounts` with source `own`

#### Scenario: CAT-006.b Two could fit
- **GIVEN** `50.00` `EUR` into a savings account on `2026-12-02`, and two payments of `-50.00` `EUR` to different shops from the current account on `2026-12-01`
- **WHEN** they are imported
- **THEN** neither payment to a shop SHALL be in `Between your accounts` with source `own`

#### Scenario: CAT-006.c Everyday accounts are not paired
- **GIVEN** two everyday accounts, `-20.00` `EUR` to `Example Shop` on one and `20.00` `EUR` from `Example Friend` on the other, on the same day
- **WHEN** they are imported
- **THEN** neither SHALL be in `Between your accounts`

#### Scenario: CAT-006.d Payments to an account by hand
- **GIVEN** the account by hand `Investments`, with `Example Broker` as the payee that pays into it
- **WHEN** a payment of `-200.00` `EUR` to `Example Broker` is imported
- **THEN** it SHALL be in `Between your accounts` with source `own`

#### Scenario: CAT-006.e A user's choice stays
- **GIVEN** that savings account, whose `300.00` `EUR` a user put in `Income`
- **WHEN** the current account is imported with `-300.00` `EUR` on `2026-11-30`
- **THEN** the `300.00` `EUR` SHALL stay in `Income` with source `user`

### Requirement: CAT-007 Interest and dividends are income
Money into a savings account that is no move between the user's own accounts, and dividends and interest of an investment account, corrections too, SHALL be in `Income` (`income`). No payment on a savings or investment account SHALL go to a model.

#### Scenario: CAT-007.a Interest and dividends
- **GIVEN** a savings account with interest of `24.80` `EUR`, and an investment account with dividends of `6.40` and `-1.40` `EUR`
- **WHEN** both are fetched
- **THEN** all three SHALL be in `Income` with source `income`, and no model request SHALL have been made
