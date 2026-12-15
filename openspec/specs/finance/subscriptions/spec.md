# finance/subscriptions Specification

## Purpose

What comes back: subscriptions and other plans paid every month, quarter or year, found in a bank account's payments by fixed rules with no model (P5). Filed contracts give their renewal dates; the dates of plans that are not monthly become deadlines with todos; a new plan gets one todo and a price rise one question. A user can say a plan is not one, has stopped, or set its dates, each logged and undoable (ACT-005). Money shows what goes out each month and lists the plans. Nothing reaches a bank, an account or a counterparty (P3): autodo cannot cancel anything.

## Requirements

### Requirement: SUB-001 Subscriptions
A subscription SHALL be an item of kind `subscription` in exactly one area: a counterparty, how often it is paid (`month`, `quarter` or `year`), its latest amount and currency in minor units, its first and latest payment, a state (`active`, `stopped` or `dismissed`), an optional Renews on and Cancel by date, each with where it came from (`paper` or `user`), and `about` links to the subjects it covers.

#### Scenario: SUB-001.a A subscription about a person
- **GIVEN** the subject `Sam` of kind `person` in `Household`, and an active subscription `Vodafone` of `25.00` `EUR` every month in `Household`
- **WHEN** a user links the subscription `about` `Sam` and opens it
- **THEN** it SHALL show `Vodafone`, `month`, `€ 25,00`, `Household` and `Sam`, and `Sam` SHALL list the subscription among the items about it

### Requirement: SUB-002 Found in payments, without a model
After each statement import and daily, an account's outgoing transactions SHALL be grouped by counterparty: its IBAN, else its name ignoring case, digits and punctuation. A group SHALL be a subscription when it has 3 payments, or 2 yearly, each gap within 20% of 30, 91 or 365 days (the median gap picks the cadence) and each amount within 20% of the latest. No model SHALL be called. Finding it again SHALL only update its latest payment; a `dismissed` group SHALL never return.

#### Scenario: SUB-002.a Three monthly payments
- **GIVEN** payments of `-13.99` `EUR` to `Example Streaming` with a generated `FAKE` IBAN on `2026-09-18`, `2026-10-18` and `2026-11-18`
- **WHEN** the statement is imported
- **THEN** one active subscription `Example Streaming` SHALL exist, every `month`, `13.99` `EUR`, and no model request SHALL have been made

#### Scenario: SUB-002.b Irregular or varying payments are not one
- **GIVEN** three payments to `Supermarkt Groen` 4, 19 and 43 days apart, and three monthly payments to `Example Shop` of `12.00`, `48.50` and `20.00` `EUR`
- **WHEN** the statement is imported
- **THEN** no subscription SHALL exist

#### Scenario: SUB-002.c Yearly after two
- **GIVEN** payments of `-589.00` and `-612.00` `EUR` to `Example Insurance` on `2025-02-10` and `2026-02-10`
- **WHEN** the statement is imported
- **THEN** one active subscription SHALL exist, every `year`, `612.00` `EUR`

#### Scenario: SUB-002.d Found again changes nothing
- **GIVEN** the subscription from SUB-002.a, and a dismissed subscription `Example Gym`
- **WHEN** the same statement is imported again, and a statement with three more monthly payments to `Example Gym` is imported
- **THEN** there SHALL still be one subscription `Example Streaming`, no new todo, and `Example Gym` SHALL stay dismissed

### Requirement: SUB-003 Filed contracts join
When a contract with an end date is filed (ARC-004) whose counterparty matches an active subscription in the same area by IBAN or by name as SUB-002 compares them, that subscription's Renews on SHALL become the end date, from `paper`, and the contract SHALL be related to it. A contract that matches no subscription SHALL create none.

#### Scenario: SUB-003.a A policy joins its payments
- **GIVEN** the yearly subscription `Example Insurance` in `Household`
- **WHEN** a contract `Example Insurance, car policy 2026` from `Example Insurance` ending `2027-02-10` is filed in `Household`, and another contract from `Example Builder` is filed
- **THEN** the subscription SHALL have Renews on `2027-02-10` from `paper` and the contract as related, and no subscription `Example Builder` SHALL exist

### Requirement: SUB-004 Dates of plans that are not monthly become deadlines
An active subscription not paid every month SHALL keep the fact `subscription.cancel_by` with its Cancel by date, or without one `subscription.renews_on` with its Renews on date, in its area, sourced from it. Both are `date` keys (SBJ-002) with deadline rules: `Last day to cancel`, 30 days, and `Decide on renewal`, 14 days, so they get todos as deadlines do (TSK-003 to TSK-005). A monthly one SHALL have neither fact.

#### Scenario: SUB-004.a A yearly plan gets its todo
- **GIVEN** today is `2026-12-15`, `todo.create` at `act_with_undo` in `Household`, and the yearly subscription `Example Insurance` with Cancel by `2027-01-10`
- **WHEN** the daily check runs
- **THEN** exactly one todo `Last day to cancel: Example Insurance` due `2027-01-10` SHALL exist

#### Scenario: SUB-004.b A monthly plan gets none
- **GIVEN** the monthly subscription `Vodafone` with Renews on `2027-01-10` and Cancel by `2026-12-20` set by a user
- **WHEN** the daily check runs
- **THEN** no fact `subscription.cancel_by` or `subscription.renews_on` SHALL exist for it, and no todo SHALL follow it up apart from SUB-005's

#### Scenario: SUB-004.c Without Cancel by, the renewal
- **GIVEN** today is `2027-02-28` and the quarterly subscription `Example Hosting` with Renews on `2027-03-08` and no Cancel by
- **WHEN** the daily check runs
- **THEN** exactly one todo `Decide on renewal: Example Hosting` due `2027-03-08` SHALL exist

### Requirement: SUB-005 A new subscription gets one todo
When a subscription is found for the first time, the assistant SHALL request `todo.create` once through the executor: titled `New subscription: <counterparty>. Keep it?`, with no due date, in its area, following up the subscription. It SHALL get no second one, even after the todo is undone or dismissed.

#### Scenario: SUB-005.a First found, one todo
- **GIVEN** `todo.create` at `act_with_undo` in `Household`
- **WHEN** the statement from SUB-002.a is imported twice
- **THEN** exactly one todo `New subscription: Example Streaming. Keep it?` SHALL exist, following up the subscription

### Requirement: SUB-006 A price rise asks once
When the newest payment of an active subscription is more than 5% above the payment before it, the subscription SHALL say `Went up` with both amounts, and the assistant SHALL raise one question (CHT-006) in its area about it: `<counterparty> went up from <old> to <new> a <period>. Keep it?`, with the answers `Keep it` and `I'll cancel it`. A later rise to another amount SHALL raise a new question; the same amount SHALL not.

#### Scenario: SUB-006.a Up by more than five percent
- **GIVEN** monthly payments to `Example Streaming` of `11.99`, `11.99` and `13.99` `EUR`, and monthly payments to `Example Music` of `17.99`, `17.99` and `18.49` `EUR`
- **WHEN** the statement is imported
- **THEN** `Example Streaming` SHALL say `Went up` from `€ 11,99` to `€ 13,99`, and `Example Music` SHALL NOT

#### Scenario: SUB-006.b One question per new amount
- **GIVEN** the rise of `Example Streaming` from SUB-006.a
- **WHEN** the daily check runs twice, and then a statement with one more payment of `13.99` `EUR` is imported
- **THEN** exactly one open question `Example Streaming went up from € 11,99 to € 13,99 a month. Keep it?` SHALL be a card on Today

### Requirement: SUB-007 Not a subscription, It has stopped, the dates
A user SHALL be able to say of a subscription `Not a subscription`, which makes it `dismissed`; `It has stopped`, which makes it `stopped` until a new payment of its group arrives; and set its Renews on and Cancel by, from `user`. Each SHALL be an `internal` acting tool at level `act`, logged with the user as actor and undoable (ACT-005), and SHALL settle the facts of SUB-004 accordingly (TSK-005).

#### Scenario: SUB-007.a Not a subscription, then Undo
- **GIVEN** the active subscription `Example Gym`
- **WHEN** a user says `Not a subscription`, and then presses `Undo`
- **THEN** it SHALL first be `dismissed` and out of the list, and then `active` again, and the action log SHALL hold both actions by the user

#### Scenario: SUB-007.b Stopped until it pays again
- **GIVEN** the active subscription `Example Streaming`
- **WHEN** a user says `It has stopped`, and later a statement with a new payment to `Example Streaming` is imported
- **THEN** it SHALL be `stopped` and out of the list, and after the import `active` again

#### Scenario: SUB-007.c Setting the dates of a yearly plan
- **GIVEN** today is `2026-12-15` and the yearly subscription `Example Insurance` with no dates
- **WHEN** a user sets Cancel by `2027-01-10`
- **THEN** it SHALL hold Cancel by `2027-01-10` from `user`, and a todo `Last day to cancel: Example Insurance` due `2027-01-10` SHALL exist

### Requirement: SUB-008 Comes back, on Money
Money SHALL show for the areas in view a sentence: what goes out every month on active subscriptions (others counted per month) and how many, with `How so?` listing each monthly share, largest first. A list `Comes back` SHALL give each one's counterparty, what it is, how often, next date, amount and at most one tag: `New`, `Went up`, or `Cancel by <date>` when not monthly. Its payments in In and out SHALL say how often. Currencies SHALL never be added up.

#### Scenario: SUB-008.a The sentence and the list
- **GIVEN** the synthetic world, with active subscriptions of `412.00`, `25.00`, `17.99` (new) and `13.99` (went up) `EUR` every month and `612.00` `EUR` every year in `Household`
- **WHEN** a user opens Money with `Household` in view, and presses `How so?` on that sentence
- **THEN** the sentence SHALL say `€ 519,98` and `5`, its rows SHALL list `€ 412,00` first and the yearly one as `€ 51,00`, and `Comes back` SHALL show the five with the tags `New` and `Went up`

### Requirement: SUB-009 A subscription, opened
An opened subscription SHALL show, in order: name, amount and how often; In short; its question or todo from Today, answered there; Dates, with their source, whether a todo comes, and `Set the dates`; For, its subjects; Payments, the latest four with a rise marked; Related, its paper; `It has stopped` and `Not a subscription`, saying autodo cannot cancel anything; and where it was put.

#### Scenario: SUB-009.a A rise answered in the sheet
- **GIVEN** the synthetic world, with the rise of `Netflix` from `€ 11,99` to `€ 13,99` asked on Today
- **WHEN** a user opens `Netflix` in Money and presses `Keep it`
- **THEN** the question SHALL be answered with a way to undo it, and the sheet SHALL show four payments with the newest marked as a rise

### Requirement: SUB-010 Money never cancels
No call made for subscriptions SHALL reach a bank, an account or a counterparty, and no subscription tool SHALL have an external effect class.

#### Scenario: SUB-010.a Only internal effects
- **WHEN** the tools of the subscriptions module are listed and the contract of the Money screen is checked
- **THEN** every subscription tool SHALL have the effect class `internal`, and every subscription endpoint that is not a `GET` SHALL be one of not a subscription, it has stopped, set the dates and undo
