## ADDED Requirements

### Requirement: BRF-020 Today's events
The Today API SHALL return today's events (EVT) of the area in view that are `planned` or `proposed`, in start order with the all-day ones first. Today SHALL show them in a block titled "Today" with each event's time, title and place, a Maybe with Keep and Not right, and a link to the Calendar. With no events today the block SHALL NOT be shown. On a phone it SHALL come after the cards, on a wide screen at the top of the column beside them.

#### Scenario: BRF-020.a Today's events
- **GIVEN** today is `2026-12-09`, the planned event `Parents' evening` at `16:00`, the proposed event `Washing machine delivery` from `13:00` to `17:00`, and the event `Call with Studio Vos` on `2026-12-10`
- **WHEN** `alex` opens Today
- **THEN** the Today block SHALL list `Washing machine delivery` as Maybe and then `Parents' evening`, and SHALL NOT list `Call with Studio Vos`

#### Scenario: BRF-020.b The way to the Calendar
- **WHEN** `alex` presses Calendar in the Today block
- **THEN** the Calendar SHALL open on this week

#### Scenario: BRF-020.c No events today
- **GIVEN** no events today
- **WHEN** `alex` opens Today
- **THEN** no Today block SHALL be shown

## MODIFIED Requirements

### Requirement: BRF-013 The outlook
The Today API SHALL return the outlook: the open todos with a due date that have not come up, the deadlines (TSK-001) without a todo, the end of the VAT period of each filing scope (VAT-002), and the planned events (EVT) after today, that fall within the next 14 days, ordered by date, at most 5, each with its date, the item it links to and its state where autodo knows it, and the number left out.

#### Scenario: BRF-013.a What is coming
- **GIVEN** today is `2026-12-09`, the todo `Book the car inspection` due `2026-12-20` with lead time 3, the deadline `example.expiry` `2026-12-15` of `Family car` without a todo, and the todo `File the tax return` due `2027-05-01`
- **WHEN** a user opens Today
- **THEN** the outlook SHALL list `Family car` on `2026-12-15` and then `Book the car inspection` on `2026-12-20`, and SHALL NOT list `File the tax return`

#### Scenario: BRF-013.b The VAT return in the outlook
- **GIVEN** today is `2026-12-20` and the filing scope `Business` with quarterly periods
- **WHEN** a user opens Today with `Business` in view
- **THEN** the outlook SHALL list the end of the period on `2026-12-31` with the VAT of the period so far

#### Scenario: BRF-013.c Events in the outlook
- **GIVEN** today is `2026-12-09`, the planned event `Museum trip` on `2026-12-17`, the proposed event `Christmas dinner at school` on `2026-12-17`, and the planned event `Parents' evening` today
- **WHEN** a user opens Today
- **THEN** the outlook SHALL list `Museum trip` on `2026-12-17`, and SHALL NOT list the other two
