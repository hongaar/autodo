## ADDED Requirements

### Requirement: SCP-010 An area has a paper stock
Every area SHALL have a paper stock: `mint`, `sky`, `butter` or `lilac`. A new area SHALL
get the first stock in that order that no other area uses, and `mint` again when all are used. The user SHALL
be able to change it. `pink` SHALL belong to All areas and SHALL not be given to an area. No behaviour SHALL
depend on the stock beyond how the area is drawn.

#### Scenario: SCP-010.a Stocks in order
- **GIVEN** an instance whose only area is `Household`
- **WHEN** the user adds the area `Business`
- **THEN** `Household` SHALL have the stock `mint` and `Business` the stock `sky`

#### Scenario: SCP-010.b Changing a stock
- **WHEN** the user gives `Business` the stock `butter`
- **THEN** the stock SHALL be stored with the area, and a stock of `pink` SHALL be refused
