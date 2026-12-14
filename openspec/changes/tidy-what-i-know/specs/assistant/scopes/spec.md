## MODIFIED Requirements

### Requirement: SCP-015 Effective context of an area
An area's effective context SHALL hold its name, charter, rules and non-sensitive facts (MEM-004), and nothing of any other area. It SHALL fit the workload's context size, at one token per 4 characters. The charter SHALL always be included. Other items SHALL be left out as needed, the lowest-confidence and then oldest facts first. The build SHALL report what was left out.

#### Scenario: SCP-015.a Only the area's own context
- **GIVEN** the area `Household` with the charter `Family of four` and the fact `Bin day is Tuesday`, and the area `Garden` with the charter `Allotment garden`
- **WHEN** the effective context of `Garden` is built
- **THEN** it SHALL contain `Allotment garden`, and SHALL NOT contain `Family of four` or `Bin day is Tuesday`

#### Scenario: SCP-015.b Over budget, the weakest facts go first
- **GIVEN** the area `Household` with a charter and four facts, two with confidence `0.5` and two with `0.9`, and a context size that fits the charter and two facts
- **WHEN** the effective context of `Household` is built
- **THEN** it SHALL contain the charter and the two facts with confidence `0.9`, and SHALL leave out the two with `0.5`

#### Scenario: SCP-015.c Preview with what was left out
- **GIVEN** the area from SCP-015.b
- **WHEN** the effective context of `Household` is built for `scope.assign`
- **THEN** it SHALL report the two facts that were left out
