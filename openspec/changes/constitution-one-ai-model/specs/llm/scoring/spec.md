## ADDED Requirements

### Requirement: MSC-010 Every call is measured
Every call, to a model on this computer or not, SHALL be recorded with: the call id, the workload, the service, the model id, whether the output matched the schema, the confidence, the latency, the input and output tokens, the cost, and the outcome (`accepted`, `low confidence`, `invalid`, `unreachable`, `waiting`). No input or output text SHALL be stored. Each call SHALL return its call id to the caller.

#### Scenario: MSC-010.a A call is measured
- **GIVEN** a chosen model that answers with confidence `0.4` while `ai.threshold` is `0.70`
- **WHEN** a workload is called
- **THEN** one call SHALL be recorded under the returned call id with the outcome `low confidence`, its latency, tokens and cost

## MODIFIED Requirements
### Requirement: MSC-006 User feedback is recorded against the model
A user's approval, edit, rejection or undo of an action from a workload call (ACT-007), correction of a placed item (SCP-006.b), or vote on a chat reply (CHT-007) SHALL be recorded against the call (MSC-010), and so its model: `agree` for an unedited approval or a thumbs up, `disagree` otherwise. Only the last outcome per call and user SHALL count. No input or output text SHALL be stored with it.

#### Scenario: MSC-006.a Approvals and undos
- **GIVEN** two actions that came from calls answered by the same local model on `scope.assign`
- **WHEN** a user approves the first unchanged and undoes the second
- **THEN** the agreement of that model on `scope.assign` SHALL count one agreement out of two outcomes

### Requirement: MSC-005 Developer eval harness
A developer SHALL be able to run a workload's eval set against a model endpoint of their choosing from the repository, outside the app, and get the accuracy, schema-valid rate and median latency per workload. The harness SHALL send only the synthetic eval sets, SHALL take the endpoint only from its explicit arguments, and SHALL NOT be part of the gate or CI.

#### Scenario: MSC-005.a Harness against a test server
- **GIVEN** a local test server speaking the OpenAI chat completions API
- **WHEN** a developer runs the harness for `mail.triage` with that server's URL and a model id
- **THEN** it SHALL print the case count, accuracy, schema-valid rate and median latency, and it SHALL exit with an error without contacting anything when no endpoint is given

### Requirement: MSC-008 Eval cases with known values
An eval case MAY list known values (RED-005). The developer harness (MSC-005) SHALL run such a case twice, once with those values as known values and once without, and SHALL count it as correct only when both answers match.

#### Scenario: MSC-008.a A case with known values runs with and without them
- **GIVEN** a `chat.respond` eval case with the known value `my car` labelled `CAR` that expects the tool `subject.find`, and a test server that calls `subject.find` when it receives `my car` and no tool when it receives `[CAR_1]`
- **WHEN** a developer runs the harness for `chat.respond` against that server
- **THEN** the server SHALL have received the case once with `my car` and once with `[CAR_1]`, and the case SHALL count as not correct

## REMOVED Requirements

### Requirement: MSC-001 Every call is measured
**Reason**: Its attempts, classes and escalations belonged to the cascade. One call to one model is measured by MSC-010.
**Migration**: The attempt records become one record per call; rc data is wiped.

### Requirement: MSC-002 Eval sets and eval runs
**Reason**: With one chosen model there is nothing for in-app eval runs to rank. The synthetic eval sets stay for the developer harness (MSC-005).
**Migration**: Stored eval results are dropped from the schema.

### Requirement: MSC-003 Sampled judge
**Reason**: The judge needed a second, larger online model; with one model there is none.
**Migration**: `ai.judge_rate` is dropped.

### Requirement: MSC-007 Personal eval set
**Reason**: Personal eval cases only fed in-app eval runs, which go.
**Migration**: Stored personal eval cases are dropped from the schema.
