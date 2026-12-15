## ADDED Requirements

### Requirement: CFG-042 A warranty in What I know
The Change sheet of a person or thing in What I know (CFG-036) SHALL show, when it has a `warranty` fact, a Warranty part: the date the warranty ends, or that it ended, with `2 years by law` when it was counted, and the date it was bought with the shop and amount of the paper it came from, which opens. One without SHALL offer Add one.

#### Scenario: CFG-042.a The warranty part
- **GIVEN** the receipt of WRT-002.a filed
- **WHEN** a user opens the Change of `Bosch dishwasher`
- **THEN** it SHALL say under warranty until 2 November 2028, 2 years by law, and bought on 2 November 2026 at `Coolblue` for € 649,00, with the receipt to open

#### Scenario: CFG-042.b A thing without a warranty
- **GIVEN** the thing `Eneco` without `warranty` facts
- **WHEN** a user opens its Change
- **THEN** it SHALL offer Add one for a warranty

### Requirement: CFG-043 Changing a warranty
Change or Add on a warranty (CFG-042) SHALL open a form for the date it was bought and the date the warranty ends. An empty end date SHALL mean two years after the date it was bought. Save SHALL store both through the action log as `warranty.track` by that user, replacing the current values (SBJ-003).

#### Scenario: CFG-043.a A longer warranty from the maker
- **GIVEN** `Bosch dishwasher` with `warranty.until` `2028-11-02`, counted by law
- **WHEN** `alex` opens its Change, presses Change on the warranty, enters `2031-11-02` and saves
- **THEN** `Bosch dishwasher` SHALL hold `warranty.until` `2031-11-02`, the part SHALL no longer say `2 years by law`, and the action log SHALL record it by `user:alex`

#### Scenario: CFG-043.b Empty means by law
- **GIVEN** the thing `Gazelle bike` without `warranty` facts
- **WHEN** `alex` presses Add one, enters bought on `2026-05-31`, leaves the end date empty and saves
- **THEN** it SHALL hold `warranty.bought_on` `2026-05-31` and `warranty.until` `2028-05-31`
