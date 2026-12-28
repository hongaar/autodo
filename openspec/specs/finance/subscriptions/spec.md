# finance/subscriptions Specification

## Purpose

What comes back: subscriptions and other plans paid every month, quarter or year, found in a bank account's payments by fixed rules with no model (P5). Filed contracts give their renewal dates; the dates of plans that are not monthly become deadlines with todos; a plan that began after its account was added gets one todo and a price rise one question. A user can say a plan is not one, has stopped, or set its dates, each logged and undoable (ACT-005). Money shows what goes out each month and lists the plans. Nothing reaches a bank, an account or a counterparty (P3): autodo cannot cancel anything.

## Requirements

### Requirement: SUB-001 Subscriptions
A subscription SHALL be an item of kind `subscription` in exactly one area: a counterparty, how often it is paid (`month`, `quarter` or `year`), its latest amount and currency in minor units, its first and latest payment, a state (`active`, `stopped` or `dismissed`), an optional Renews on and Cancel by date, each with where it came from (`paper` or `user`), and `about` links to the subjects it covers.

#### Scenario: SUB-001.a A subscription about a person
- **GIVEN** the subject `Sam` of kind `person` in `Household`, and an active subscription `Vodafone` of `25.00` `EUR` every month in `Household`
- **WHEN** a user links the subscription `about` `Sam` and opens it
- **THEN** it SHALL show `Vodafone`, `month`, `€ 25,00`, `Household` and `Sam`, and `Sam` SHALL list the subscription among the items about it

### Requirement: SUB-002 Found in payments, without a model
After each statement import and daily, an account's outgoing transactions SHALL be grouped by payee (LED-031): its IBAN, else its name ignoring case, digits and punctuation. A group SHALL be a subscription when it has 3 payments, or 2 yearly, each gap within 20% of 30, 91 or 365 days (the median gap picks the cadence) and each amount within 20% of the latest. No model SHALL be called. Finding it again SHALL only update its latest payment; a `dismissed` group SHALL never return.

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
When a contract or a policy (SUB-011) whose counterparty matches an active subscription in the same area by IBAN or by name as SUB-002 compares them is filed, it SHALL be related to that subscription and set its terms, and an end date SHALL become its Renews on, from `paper`. A contract that matches no subscription SHALL create none, unless SUB-012 makes one.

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
When a subscription found for the first time is new, the assistant SHALL request `todo.create` once: titled `New subscription: <counterparty>. Keep it?`, with no due date, in its area, following it up. It SHALL never get a second one. It is new when its group's first payment is on or after the day its account was added and the account's oldest payment is more than one period plus 20% (SUB-002) before that. One that is not new SHALL get no todo.

#### Scenario: SUB-005.a First found, one todo
- **GIVEN** `todo.create` at `act_with_undo` in `Household`, and the account added on `2026-09-01` with a payment on `2026-08-01`
- **WHEN** the statement from SUB-002.a is imported twice
- **THEN** exactly one todo `New subscription: Example Streaming. Keep it?` SHALL exist, following up the subscription

#### Scenario: SUB-005.b Already running when the account is added
- **GIVEN** `todo.create` at `act_with_undo` in `Household`, and no accounts
- **WHEN** the statement from SUB-002.a is imported on `2026-12-15`, a later one adds a payment on `2026-12-18`, and the daily check runs
- **THEN** the subscription SHALL be active and no todo SHALL exist

#### Scenario: SUB-005.c Too little history to tell
- **GIVEN** `todo.create` at `act_with_undo` in `Household`, and the account added on `2026-09-05` with its oldest payment on `2026-09-01`
- **WHEN** the statement from SUB-002.a is imported and the daily check runs
- **THEN** the subscription SHALL be active and no todo SHALL exist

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
Money SHALL show for the areas in view what goes out every month on active subscriptions (others per month) and how many, with `How so?` listing each monthly share, largest first. `Comes back` SHALL give each one's name, what it is, how often, next date, amount and the first tag that applies: `New`, `Went up`, `Cancel by <date>` when not monthly, `Fixed until <date>` for a contract's term ahead, else `Runs on monthly`. Its payments SHALL say how often. Currencies SHALL never be added up.

#### Scenario: SUB-008.a The sentence and the list
- **GIVEN** the synthetic world, with active subscriptions of `412.00`, `142.10`, `61.50`, `25.00`, `17.99` (new) and `13.99` (went up) `EUR` every month and `612.00` `EUR` every year in `Household`
- **WHEN** a user opens Money with `Household` in view, and presses `How so?` on that sentence
- **THEN** the sentence SHALL say `€ 723,58` and `7`, its rows SHALL list `€ 412,00` first and the yearly one as `€ 51,00`, and `Comes back` SHALL show the seven with the tags `New` and `Went up`

#### Scenario: SUB-008.b Contract tags
- **GIVEN** the synthetic world, with `Eneco` fixed until `1 Feb 2027` and `Ziggo` whose fixed term has ended
- **WHEN** a user opens Money
- **THEN** `Eneco` SHALL carry the tag `Fixed until 1 Feb` and `Ziggo` the tag `Runs on monthly`

### Requirement: SUB-009 A subscription, opened
An opened subscription SHALL show, in order: name, amount, how often; In short; its question or todo, answered there; with a contract, Contract (its terms, their source, which todos come, `Change the contract`), else Dates (source, whether a todo comes, `Set the dates`); For; the latest four Payments, a rise marked; Related; under `Improve this`, `Give it another name`, `Not a subscription` and `It has stopped`, saying autodo cancels nothing; and where it was put.

#### Scenario: SUB-009.a A rise answered in the sheet
- **GIVEN** the synthetic world, with the rise of `Netflix` from `€ 11,99` to `€ 13,99` asked on Today
- **WHEN** a user opens `Netflix` in Money and presses `Keep it`
- **THEN** the question SHALL be answered with a way to undo it, and the sheet SHALL show four payments with the newest marked as a rise

#### Scenario: SUB-009.b A phone contract opened
- **GIVEN** the synthetic world, with `Vodafone` whose contract is fixed until `22 Apr 2027` with its handset paid off the same day, for `Noor`
- **WHEN** a user opens `Vodafone` in Money
- **THEN** the sheet SHALL show Contract with `Phone`, `22 Apr 2027` and `Phone paid off`, no Dates part, and `Noor` under For

### Requirement: SUB-010 Money never cancels
No call made for subscriptions SHALL reach a bank, an account, a counterparty or a comparison site, and no subscription tool SHALL have an external effect class.

#### Scenario: SUB-010.a Only internal effects
- **WHEN** the tools of the subscriptions module are listed and the contract of the Money screen is checked
- **THEN** every subscription tool SHALL have the effect class `internal`, and every subscription endpoint that is not a `GET` SHALL be one of not a subscription, it has stopped, give it another name, set the dates, change the contract and undo

### Requirement: SUB-011 The terms of a contract
For a `contract` or `policy` paper, `document.extract_fields` (ARC-003) SHALL also return what the paper states of: its kind (`energy`, `phone`, `internet`, `insurance`, `other`), the notice, what follows the term (`monthly` or `renews`), the monthly amount, a phone's handset paid-off date, and the names it is for. Its end date is the end of the fixed term. A value that does not parse SHALL be dropped alone. A `policy` SHALL count as a contract of kind `insurance` (ARC-004, SUB-003, SUB-012).

#### Scenario: SUB-011.a An energy contract's terms
- **GIVEN** a fake model that answers type `contract`, kind `energy`, counterparty `Example Energy`, end date `2027-02-01`, notice `30 days`, after the term `monthly`, monthly amount `142.10` `EUR`, for `Home` and confidence `0.9`
- **WHEN** a PDF is filed in `Household`
- **THEN** the paper SHALL hold those terms, with the amount as `14210` `EUR`, and exactly one model request SHALL have been made

#### Scenario: SUB-011.b A bad value is dropped alone
- **GIVEN** a fake model that answers type `contract`, kind `phone`, handset paid off `soon` and monthly amount `25,0,0`
- **WHEN** a PDF is filed
- **THEN** the paper SHALL be a contract of kind `phone` with no handset date and no monthly amount, and SHALL NOT be marked `needs review`

#### Scenario: SUB-011.c A policy counts as an insurance contract
- **GIVEN** the yearly subscription `Example Insurance` in `Household`, and a fake model that answers type `policy`, counterparty `Example Insurance` and end date `2027-02-10`
- **WHEN** the PDF is filed in `Household`
- **THEN** the paper SHALL be of kind `insurance`, `Household` SHALL hold the fact `contract.end_date` `2027-02-10` sourced from it, and the subscription SHALL have Renews on `2027-02-10` from `paper` with the paper related

### Requirement: SUB-012 A contract joins or makes its plan
When a contract with a monthly amount is filed, it SHALL join the active subscription it matches as SUB-003 does. If none matches, an active monthly subscription SHALL be made in the paper's area from `paper`, named after the counterparty, with the monthly amount, no payments, and the contract related. When SUB-002 later finds a group whose counterparty, as it compares names, equals that subscription's, the group SHALL become that subscription and no second one SHALL be made.

#### Scenario: SUB-012.a The paper comes first
- **GIVEN** no subscriptions, and the energy contract of SUB-011.a
- **WHEN** it is filed, and then a statement with three monthly payments of `-142.10` `EUR` to `EXAMPLE ENERGY` is imported
- **THEN** after the filing one active subscription `Example Energy` of `142.10` `EUR` every `month` SHALL exist with the contract related and no payments, and after the import still exactly one, with three payments

#### Scenario: SUB-012.b The payments come first
- **GIVEN** the monthly subscription `Example Mobile` found in payments
- **WHEN** a contract of kind `phone` from `Example Mobile` with a monthly amount is filed
- **THEN** there SHALL still be one subscription `Example Mobile`, with the contract related and its terms

### Requirement: SUB-013 Compare offers
A subscription with a contract of kind `energy`, `phone` or `internet` SHALL be titled `<counterparty>, <kind>` and keep in its area the fact `contract.fixed_until` with the end of the fixed term while it is ahead: a `date` key (SBJ-002) with the deadline rule `Compare offers`, 60 days (TSK-003 to TSK-005). An `energy` one that runs on monthly after its term SHALL keep that fact on the next anniversary of the term's end that is ahead. No date SHALL come from a country's rules.

#### Scenario: SUB-013.a Before the fixed term ends
- **GIVEN** today is `2026-12-15`, `todo.create` at `act_with_undo` in `Household`, and the subscription and contract of SUB-012.a
- **WHEN** the daily check runs
- **THEN** exactly one todo `Compare offers: Example Energy, energy` due `2027-02-01` SHALL exist, and no todo `Decide on renewal` for that contract

#### Scenario: SUB-013.b Energy that runs on, once a year
- **GIVEN** `todo.create` at `act_with_undo` in `Household`, and an energy subscription whose fixed term ended `2025-04-01` and runs on monthly
- **WHEN** the daily check runs on `2027-02-20`, and again on `2027-04-02`
- **THEN** the fact `contract.fixed_until` SHALL first be `2027-04-01` with a todo `Compare offers` due then, and then `2028-04-01`

#### Scenario: SUB-013.c Internet that runs on gets none
- **GIVEN** an internet subscription whose fixed term ended `2024-03-01` and runs on monthly
- **WHEN** the daily check runs
- **THEN** no fact `contract.fixed_until` SHALL exist for it, and no todo SHALL follow it up

### Requirement: SUB-014 A phone that is paid off
A subscription with a contract of kind `phone` and a date its handset is paid off SHALL keep the fact `contract.device_paid_off` with that date in its area while it is ahead, a `date` key with the deadline rule `Phone paid off, consider SIM-only`, 30 days.

#### Scenario: SUB-014.a One todo before it is paid off
- **GIVEN** today is `2027-03-25`, `todo.create` at `act_with_undo` in `Household`, and the subscription `Example Mobile, phone` with the handset paid off on `2027-04-22`
- **WHEN** the daily check runs twice
- **THEN** exactly one todo `Phone paid off, consider SIM-only: Example Mobile, phone` due `2027-04-22` SHALL exist

### Requirement: SUB-015 Who a contract is for
Each name a contract is for SHALL be matched to a subject in its area by name, ignoring case, when exactly one has it, and otherwise a new subject SHALL be made, as IDD-004 does. The paper and its subscription SHALL be linked `about` each, logged and undoable.

#### Scenario: SUB-015.a A phone for Sam, energy for the house
- **GIVEN** the subject `Sam` in `Household` and no subject `Home`
- **WHEN** a phone contract for `sam` and the energy contract of SUB-011.a are filed in `Household`
- **THEN** the phone's subscription SHALL be about `Sam`, a subject `Home` SHALL exist, the energy subscription and its paper SHALL be about `Home`, and the action log SHALL say why

### Requirement: SUB-016 Change the contract
A user SHALL be able to set a subscription's contract terms: the end of its fixed term, the notice, and for a phone the date its handset is paid off, from `user`. It SHALL be an `internal` acting tool at level `act`, logged with the user as actor and undoable (ACT-005), and SHALL settle the facts of SUB-013 and SUB-014 (TSK-005). Its `Compare offers` and `Phone paid off` todos SHALL show in its sheet, where they can be marked done.

#### Scenario: SUB-016.a A later end, then Undo
- **GIVEN** today is `2026-12-15` and the subscription and todo of SUB-013.a
- **WHEN** a user sets the end of the fixed term to `2027-06-01`, and then presses `Undo`
- **THEN** the todo due `2027-02-01` SHALL first be settled and no todo SHALL be open until `2027-04-02`, and after Undo the fact SHALL be `2027-02-01` again, and the action log SHALL hold both actions by the user

#### Scenario: SUB-016.b Compare offers, in the sheet
- **GIVEN** the synthetic world, with the todo `Compare offers: Eneco, energy`
- **WHEN** a user opens `Eneco` in Money and marks that todo done
- **THEN** the todo SHALL be done with a way to undo it, and the sheet SHALL still show the Contract part

### Requirement: SUB-017 Cancelling after a price rise leaves a todo
Answering `I'll cancel it` on the question of SUB-006 SHALL leave one open todo `Cancel <counterparty>` that follows up the subscription, with the user as actor, due on its Cancel by or else its Renews on when that is ahead. An open todo that asks whether to keep the same subscription SHALL become that todo in place of a second one. Undo SHALL ask the question again and take the todo back.

#### Scenario: SUB-017.a A todo to cancel, and Undo
- **GIVEN** the open question about the rise of `Example Streaming` from SUB-006.b
- **WHEN** a user answers `I'll cancel it`, and then presses Undo
- **THEN** the open todo `Cancel Example Streaming` SHALL first follow up the subscription, and then be gone with the question open again

#### Scenario: SUB-017.b One todo, not two
- **GIVEN** the open todo `New subscription: Example Streaming. Keep it?` and the open question about its rise
- **WHEN** a user answers `I'll cancel it` on the question
- **THEN** the only open todo about it SHALL be `Cancel Example Streaming`

### Requirement: SUB-018 Known by its payee
Payments through one payment service SHALL be separate groups by payee (LED-031). A subscription found under what the bank called the other side SHALL move to the payee once that is known, with its state and dates; an active one that mixed payees and fits none SHALL be stopped.

#### Scenario: SUB-018.a Two shops through one payment service
- **GIVEN** three monthly payments of `-7.00` `EUR` and three of `-12.50` `EUR` to `STICHTING DERDENGELDEN BUCKAROO` with one IBAN, the first described `Huurhulp regio Oost: Kosten`, the second `Example Sports: Lidmaatschap`
- **WHEN** the statement is imported
- **THEN** two active subscriptions SHALL exist, `Huurhulp regio Oost` and `Example Sports`

#### Scenario: SUB-018.b One that was known by the payment service
- **GIVEN** an active and a dismissed subscription kept under a payment service's name and IBAN, each with payments that name their payee
- **WHEN** the daily check runs
- **THEN** each SHALL have its payee's name, the first SHALL be active and the second dismissed, and no other subscription SHALL exist

### Requirement: SUB-019 A name of your own
A user SHALL be able to give an active subscription another name, logged and with Undo. It SHALL stand for it everywhere: Comes back, `How so?`, its sheet, new todos and questions, and its payments in In and out. The name its payments give SHALL stay what finding and contracts match by, and SHALL stay visible on its sheet and in what the bank says. Finding it again SHALL keep the given name; an empty one SHALL take it away.

#### Scenario: SUB-019.a Renamed, found again, and undone
- **GIVEN** the active subscription `Example Payments` of `7.00` `EUR` every year
- **WHEN** a user calls it `Room Register`, a statement with its next payment is imported, and the user presses `Undo`
- **THEN** it SHALL be called `Room Register`, also after the import, with `Example Payments` kept as what its payments say, and `Example Payments` after `Undo`, and the action log SHALL hold the change by the user

#### Scenario: SUB-019.b One name everywhere
- **GIVEN** the synthetic world, with `Eneco` every month and its payment in In and out
- **WHEN** a user opens it in Money, presses `Give it another name` under `Improve this`, enters `Power at home` and presses `Save`
- **THEN** its sheet, Comes back and its payment in In and out SHALL say `Power at home`, its sheet SHALL say `Paid to Eneco.`, and the payment SHALL still show `Eneco` under what the bank says

#### Scenario: SUB-019.c Its todos follow
- **GIVEN** the yearly subscription `Example Payments`, called `Room Register`, with no dates
- **WHEN** a user sets Cancel by a day three weeks ahead
- **THEN** a todo `Last day to cancel: Room Register` SHALL exist

### Requirement: SUB-020 No subscriptions between your own accounts
Transactions on savings and investment accounts (LED-033), and payments in `Between your accounts` with source `own` or `user`, SHALL NOT make a subscription. An active subscription whose payments all become such moves SHALL no longer be listed, without a todo, and SHALL be listed again when that is undone.

#### Scenario: SUB-020.a A monthly deposit
- **GIVEN** three monthly payments of `-200.00` `EUR` to `Example Broker`, found as a subscription
- **WHEN** a user adds an investment account by hand with `Example Broker` as its payee
- **THEN** what comes back SHALL no longer list `Example Broker`, and no todo SHALL be made
