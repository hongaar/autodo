## MODIFIED Requirements

### Requirement: TUN-013 A preview changes nothing
A preview SHALL NOT change any item, propose or apply any action, or record any feedback,
episode or example. Its calls SHALL be measured (MSC-010) and logged (LLM-009) as `preview`.

#### Scenario: TUN-013.a A preview changes nothing
- **GIVEN** that preview has finished
- **WHEN** the items, the action log, the episodes, the examples and the scoreboard are read
- **THEN** none of them SHALL have changed, and the egress and call logs SHALL hold the 20 calls marked `preview`
