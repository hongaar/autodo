## ADDED Requirements

### Requirement: RED-007 Bare placeholders are restored
A placeholder a call created (RED-002) SHALL also be restored when the model's output gives it without the brackets (`<KIND>_<n>`), as a whole word with the same case, in every string of the output, tool calls included. A bare token the call did not create SHALL be left as it is.

#### Scenario: RED-007.a Bare placeholders are restored
- **GIVEN** the known value `my car` labelled `CAR`, and a call whose input mentions `my car`
- **WHEN** the cloud model answers with the reply `CAR_1 has 1 fact.` and a tool call whose input is `{"text": "CAR_1"}`
- **THEN** the returned reply SHALL be `my car has 1 fact.` and the tool call's input SHALL be `{"text": "my car"}`

#### Scenario: RED-007.b Bare look-alikes are left alone
- **GIVEN** the same call, which created only `[CAR_1]`
- **WHEN** the cloud model answers `CAR_2, car_1 and XCAR_1 are not CAR_1x`
- **THEN** the returned result SHALL be unchanged
