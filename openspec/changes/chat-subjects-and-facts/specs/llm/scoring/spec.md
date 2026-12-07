## ADDED Requirements

### Requirement: MSC-008 Eval cases with known values
An eval case MAY list known values (RED-005). An eval run (MSC-002, MSC-005) SHALL run such a case twice, once with those values as known values and once without, and SHALL count it as correct only when both answers match.

#### Scenario: MSC-008.a A case with known values runs with and without them
- **GIVEN** a `chat.respond` eval case with the known value `my car` labelled `CAR` that expects the tool `subject.find`, and a cloud model that calls `subject.find` when it receives `my car` and no tool when it receives `[CAR_1]`
- **WHEN** a user runs the evals for that model
- **THEN** the model SHALL have received the case once with `my car` and once with `[CAR_1]`, and the case SHALL count as not correct
