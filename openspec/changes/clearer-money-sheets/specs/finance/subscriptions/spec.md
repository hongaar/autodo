## ADDED Requirements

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

## MODIFIED Requirements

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

