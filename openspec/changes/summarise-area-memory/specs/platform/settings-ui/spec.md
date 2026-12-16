## ADDED Requirements

### Requirement: CFG-044 The summary in What I know
When an area has a current summary (MEM-015, SCP-018), Facts in What I know SHALL start with it: its text, that it is used when everything doesn't fit, and how many facts and rules it was made from. "What it's made from" SHALL open a side sheet listing those facts and rules. The summary SHALL offer no Change and no Forget this. With All areas chosen, each area's summary SHALL be listed, naming its area.

#### Scenario: CFG-044.a The summary and its sources
- **GIVEN** `Household` with a current summary made from 42 facts and 7 rules
- **WHEN** a user opens Facts in What I know in `Household`, and presses "What it's made from"
- **THEN** the list SHALL start with the summary, saying it was made from 42 facts and 7 rules, and the side sheet SHALL list those 49 items

#### Scenario: CFG-044.b No current summary, no row
- **GIVEN** `Household` whose summary was made from a fact that has since been forgotten
- **WHEN** a user opens Facts in What I know in `Household`
- **THEN** no summary SHALL be listed
