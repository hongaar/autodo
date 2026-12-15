## ADDED Requirements

### Requirement: CFG-040 ID papers in What I know
The Change sheet of a person or thing in What I know (CFG-036) SHALL list, when it has any `id_document` fact, its passport, ID card and driving licence, each with the date it runs out or that it is not known, and its number as its last two characters only. Show number SHALL show the number whole, audited as a read of a sensitive fact. A person or thing without one SHALL offer Add one, which lists the three.

#### Scenario: CFG-040.a The list, masked
- **GIVEN** `Noor` with `id_document.passport.expiry` `2027-04-02` and a passport number generated for the test
- **WHEN** a user opens her Change
- **THEN** Passport SHALL say it runs out on 2 April 2027 with the number's last two characters only, and ID card and Driving licence SHALL say they are not known

#### Scenario: CFG-040.b Show number
- **GIVEN** `Noor` with a passport number
- **WHEN** `alex` presses Show number
- **THEN** the whole number SHALL show, and the audit log SHALL record that `user:alex` read it

#### Scenario: CFG-040.c A thing without ID papers
- **GIVEN** the thing `Eneco` without `id_document` facts
- **WHEN** a user opens its Change
- **THEN** it SHALL offer Add one and list no ID papers until it is pressed

### Requirement: CFG-041 Changing an ID paper
Change or Add on an ID paper (CFG-040) SHALL open a form for the date it runs out and, optionally, its number. Save SHALL store them through the action log, replacing the current values (SBJ-003), and check the deadlines at once (TSK-003).

#### Scenario: CFG-041.a Adding a passport
- **GIVEN** the person `Noor` in `Household`, today `2026-12-03` and `todo.create` at `act_with_undo`
- **WHEN** `alex` opens her Change, presses Add one, then Add on Passport, enters `2027-04-02` and a number generated for the test, and saves
- **THEN** `Noor` SHALL hold both facts, the passport row SHALL show the date and the number's last two characters, and Today SHALL have the card `Renew passport: Noor`
