## MODIFIED Requirements

### Requirement: ACT-001 Every action is recorded
Every action applied or proposed through an acting tool SHALL be recorded with: the actor (`user:<name>` or `assistant`), the instance, the scope, the tool and its effect class, the inputs, a reason in plain language, the workload call ids used (MSC-010), the items used as context, the state, the result or error, the time, and whether it can be undone. An action the assistant starts without a reason SHALL be refused.

#### Scenario: ACT-001.a An applied action is recorded in full
- **GIVEN** `example.tag` at `act` in `Household`, and a workload call that produced the decision
- **WHEN** the assistant applies `example.tag` with a reason, the call id and one context item
- **THEN** the action log SHALL hold one entry with actor `assistant`, this instance, `Household`, `example.tag`, `internal`, the inputs, the reason, the call id, the context item, state `applied` and `can be undone`

#### Scenario: ACT-001.b No reason, no action
- **WHEN** the assistant calls an acting tool without a reason
- **THEN** the call SHALL fail as `reason required`, and nothing SHALL be applied or recorded
