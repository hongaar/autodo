# documents/warranties Specification

## Purpose

Things that last come with a warranty: by law at least two years in the EU, sometimes longer from the maker. A filed receipt or invoice for such a thing makes the thing in What I know, with the day it was bought and the day its warranty ends, and the paper linked as proof of purchase. A manual joins the same thing. There is no card on Today and no list of its own: the warranty shows on the receipt, on the thing and in Find.

## Requirements

### Requirement: WRT-001 Warranty keys
The well-known keys (SBJ-002) `warranty.bought_on`, a `date` labelled `Bought on`, and `warranty.until`, a `date` labelled `Under warranty until`, SHALL be registered at start, neither sensitive nor identifying, and without a deadline rule, so no todo is made for them.

#### Scenario: WRT-001.a The keys are listed
- **WHEN** the well-known keys are listed
- **THEN** `warranty.bought_on` and `warranty.until` SHALL be there as dates with these labels and no deadline rule

#### Scenario: WRT-001.b No card on Today
- **GIVEN** the thing `Bosch dishwasher` with `warranty.until` `2027-01-10` and `todo.create` at `act_with_undo`
- **WHEN** the daily check runs on `2027-01-01`
- **THEN** no todo SHALL exist for it

### Requirement: WRT-002 A purchase that lasts becomes a thing
An invoice or receipt filed with a durable good named by its extraction (ARC-032) and an amount of `50.00` `EUR` or more, or in another currency, SHALL get `warranty.track` (effect `internal`, default `act_with_undo`) with its reason. It SHALL link the document `about` the subject in its scope whose name or an alias equals the item, ignoring case, or a new one of the kind given (`thing` when none). Undo SHALL remove the link, the facts it stored and a subject it created.

#### Scenario: WRT-002.a A dishwasher
- **GIVEN** a fake extraction of a receipt from `Coolblue` dated `2026-11-02` for `EUR 649.00`, item `Bosch dishwasher` of kind `appliance`
- **WHEN** it is filed in `Household`
- **THEN** the subject `Bosch dishwasher` of kind `appliance` SHALL exist in `Household`, the receipt SHALL be about it, and the action log SHALL record a `warranty.track` action with its reason

#### Scenario: WRT-002.b Small and passing things make nothing
- **WHEN** a receipt for `EUR 49.99` naming the item `Kettle`, and a receipt for `EUR 84.20` naming no item, are filed
- **THEN** no subject and no `warranty` fact SHALL be made, and no `warranty.track` action recorded

#### Scenario: WRT-002.c Undo
- **GIVEN** the receipt of WRT-002.a filed, and its `warranty.track` action
- **WHEN** a user undoes that action
- **THEN** `Bosch dishwasher` and its facts SHALL no longer exist, and the receipt SHALL still be filed

### Requirement: WRT-005 The dates of a purchase
`warranty.track` SHALL store `warranty.bought_on` as the document's date and `warranty.until` as the date the paper states, or else two years after the purchase date, 28 February for 29 February. They SHALL replace current values (SBJ-003). No behaviour SHALL depend on a subject kind's name (P11).

#### Scenario: WRT-005.a Two years by law
- **GIVEN** receipts for durable goods dated `2026-11-02` and `2028-02-29` without a warranty date
- **WHEN** they are filed
- **THEN** their things SHALL hold `warranty.until` `2028-11-02` and `2030-02-28`, and `warranty.bought_on` the receipt's date

#### Scenario: WRT-005.b A stated warranty wins
- **GIVEN** a fake extraction of a receipt dated `2026-11-02` for `EUR 1149.00`, item `Lenovo laptop`, warranty until `2029-11-02`
- **WHEN** it is filed in `Business`
- **THEN** `Lenovo laptop` SHALL hold `warranty.until` `2029-11-02`

### Requirement: WRT-006 Manuals join their thing
A filed manual whose extraction names a durable good SHALL be linked `about` the subject found as in WRT-002, or a new one, through `warranty.track`, without storing dates.

#### Scenario: WRT-006.a The manual joins the dishwasher
- **GIVEN** the subject `Bosch dishwasher` in `Household` with its warranty facts
- **WHEN** a manual naming the item `bosch dishwasher` is filed in `Household`
- **THEN** it SHALL be about `Bosch dishwasher`, no second subject SHALL exist, and the warranty facts SHALL be unchanged

### Requirement: WRT-003 The warranty on an opened paper
An opened invoice or receipt (ARC-030) that is about a subject with `warranty.until` SHALL show in In short the date the warranty ends, and whether that is two years by law; the subject SHALL be listed under Related.

#### Scenario: WRT-003.a The receipt says how long
- **GIVEN** the receipt of WRT-002.a filed
- **WHEN** a user opens it in Papers
- **THEN** it SHALL say it is under warranty until 2 November 2028, 2 years by law, and list `Bosch dishwasher` under Related

### Requirement: WRT-004 Looking a warranty up
A subject with `warranty.until` SHALL show the warranty in its row in What I know (CFG-036) as `Under warranty until <date>` or, after that date, `Warranty ended on <date>`, and its warranty facts SHALL reach the chat when it reads the subject, so Find can answer whether a thing is still under warranty.

#### Scenario: WRT-004.a In What I know and in the chat
- **GIVEN** `Bosch dishwasher` with `warranty.until` `2028-11-02`, and `Lenovo laptop` with `warranty.until` `2026-09-12`, on `2026-12-09`
- **WHEN** a user opens People and things, and the chat reads `Bosch dishwasher`
- **THEN** the rows SHALL say `Under warranty until 2 November 2028` and `Warranty ended on 12 September 2026`, and the chat's request SHALL hold `2028-11-02`
