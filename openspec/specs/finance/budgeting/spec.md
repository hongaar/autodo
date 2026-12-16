# finance/budgeting Specification

## Purpose

Where the money went: what went out each calendar month per spending category in the areas in view, with what is usual, and a monthly limit per category and area that a user sets, changes or removes (logged and undoable, ACT-005). Going over a limit shows only on Money: no todo, no card on Today, no notice. Nothing reaches a bank (P3).

## Requirements

### Requirement: BUD-001 Where the money went this month
For the areas in view the Money API SHALL return what went out this calendar month per spending category (CAT-001), largest first, each with its usual amount: the mean of the months with spending in it among the three before, or none. Money in, `Income` and `Between your accounts` SHALL not count; `Not sorted yet` SHALL count apart. Figures SHALL be in the reporting currency (FX-008); other currencies SHALL be listed apart, never added.

#### Scenario: BUD-001.a Per category, largest first
- **GIVEN** today is `2026-12-09`, and in `Household` this month payments of `-1150.00` (Housing), `-354.18` and `-58.12` (Groceries), `-300.00` (Between your accounts) and `2950.00` (Income) `EUR`
- **WHEN** the Money API answers for `Household`
- **THEN** it SHALL return `€ 1.562,30` in all, `Housing` `€ 1.150,00` first and `Groceries` `€ 412,30` second, and nothing for the other two

#### Scenario: BUD-001.b What is usual
- **GIVEN** `Groceries` spending of `450.00`, `0` and `486.00` `EUR` in September, October and November
- **WHEN** the Money API answers in December
- **THEN** `Groceries` SHALL be usually `€ 468,00`, and a category with no spending in those months SHALL have no usual amount

### Requirement: BUD-002 Monthly limits
A user MAY set, change or remove a monthly limit for one category in one area through the logged action `budget.set_limit`, with Undo. With a limit the Money API SHALL return, for that category in that area, what is left of it this month or how far it is over.

#### Scenario: BUD-002.a Left of a limit
- **GIVEN** `Groceries` spending of `412.30` `EUR` this month in `Household`
- **WHEN** `alex` sets a limit of `500.00` `EUR` for `Groceries` in `Household`
- **THEN** the Money API SHALL return `€ 87,70` left of `€ 500,00`, and after Undo no limit

#### Scenario: BUD-002.b Over a limit
- **GIVEN** `Eating out` spending of `164.50` `EUR` this month in `Household` and a limit of `125.00` `EUR`
- **WHEN** the Money API answers for `Household`
- **THEN** it SHALL return `Eating out` `€ 39,50` over its limit

### Requirement: BUD-003 The sentence, on Money only
Money SHALL say what went out this month, most of it on which two categories, and then the category furthest over its limit, else the one with least left. Going over a limit SHALL show only on Money: it SHALL make no todo, no card on Today and no notice.

#### Scenario: BUD-003.a The sentence
- **GIVEN** the spending of BUD-001.a with `Eating out` `€ 39,50` over its limit
- **WHEN** a user opens Money with `Household` in view
- **THEN** the sentence SHALL say the total, `housing` then `groceries`, and that `Eating out` is `€ 39,50` over its limit

#### Scenario: BUD-003.b Nothing on Today
- **GIVEN** a limit of `125.00` `EUR` for `Eating out` in `Household`
- **WHEN** a statement that takes `Eating out` over it is imported
- **THEN** no todo, no card on Today and no notice SHALL exist about it

### Requirement: BUD-004 One category in view
Pressing a category under `How so?` SHALL narrow In and out to that category, show the category beside its heading with a way to show every category again, and say its amount this month, what is usual and its limit. `Set a monthly limit` or `Change the limit` SHALL open the limit for that category in the area in view; with every area in view and spending in more than one area, it SHALL ask to pick an area first.

#### Scenario: BUD-004.a A limit set from Money
- **GIVEN** the synthetic world
- **WHEN** a user opens Money with `Household` in view, presses `How so?` on what went out, presses `Transport`, presses `Set a monthly limit`, enters `150` and presses `Save`
- **THEN** only `Transport` payments SHALL be listed, and Money SHALL say what is left of the `€ 150` limit
