# llm/scoring Specification

## Purpose

Measures every call of the chosen model, and lets developers measure models on the synthetic eval sets with the
harness in the repository, so a model's quality on autodo's work can be seen (ADR 0020).

## Requirements

### Requirement: MSC-005 Developer eval harness
A developer SHALL be able to run a workload's eval set against a model endpoint of their choosing from the repository, outside the app, and get the accuracy, schema-valid rate and median latency per workload. The harness SHALL send only the synthetic eval sets, SHALL take the endpoint only from its explicit arguments, and SHALL NOT be part of the gate or CI.

#### Scenario: MSC-005.a Harness against a test server
- **GIVEN** a local test server speaking the OpenAI chat completions API
- **WHEN** a developer runs the harness for `mail.triage` with that server's URL and a model id
- **THEN** it SHALL print the case count, accuracy, schema-valid rate and median latency, and it SHALL exit with an error without contacting anything when no endpoint is given

### Requirement: MSC-006 User feedback is recorded against the model
A user's approval, edit, rejection or undo of an action from a workload call (ACT-007), correction of a placed item (SCP-006.b), or vote on a chat reply (CHT-007) SHALL be recorded against the call (MSC-010), and so its model: `agree` for an unedited approval or a thumbs up, `disagree` otherwise. Only the last outcome per call and user SHALL count. No input or output text SHALL be stored with it.

#### Scenario: MSC-006.a Approvals and undos
- **GIVEN** two actions that came from calls answered by the same local model on `scope.assign`
- **WHEN** a user approves the first unchanged and undoes the second
- **THEN** the agreement of that model on `scope.assign` SHALL count one agreement out of two outcomes

### Requirement: MSC-008 Eval cases with known values
An eval case MAY list known values (RED-005). The developer harness (MSC-005) SHALL run such a case twice, once with those values as known values and once without, and SHALL count it as correct only when both answers match.

#### Scenario: MSC-008.a A case with known values runs with and without them
- **GIVEN** a `chat.respond` eval case with the known value `my car` labelled `CAR` that expects the tool `subject.find`, and a test server that calls `subject.find` when it receives `my car` and no tool when it receives `[CAR_1]`
- **WHEN** a developer runs the harness for `chat.respond` against that server
- **THEN** the server SHALL have received the case once with `my car` and once with `[CAR_1]`, and the case SHALL count as not correct

### Requirement: MSC-009 Tuning eval sets
A tunable workload (TUN-001) SHALL ship a synthetic tuning eval set: an ordered sequence of cases from
recurring senders, labelled as one household would, differing from the generic instructions in at least a
quarter of the cases. The developer harness (MSC-005) SHALL run it without and with examples, each case
carrying what TUN-005 would choose from earlier cases, and print both accuracies, overall and on the differing
cases. It SHALL NOT be part of the gate or CI.

#### Scenario: MSC-009.a Tuning eval set with and without examples
- **GIVEN** a local test server speaking the OpenAI chat completions API
- **WHEN** a developer runs the harness for `mail.triage` with `--tuning` and that server's URL
- **THEN** it SHALL print the case count, and the accuracy without and with examples, overall and on the cases where the household differs, and the requests with examples SHALL each carry at most 8 examples, all from earlier cases

### Requirement: MSC-010 Every call is measured
Every call, to a model on this computer or not, SHALL be recorded with: the call id, the workload, the service, the model id, whether the output matched the schema, the confidence, the latency, the input and output tokens, the cost, and the outcome (`accepted`, `low confidence`, `invalid`, `unreachable`, `waiting`). No input or output text SHALL be stored. Each call SHALL return its call id to the caller.

#### Scenario: MSC-010.a A call is measured
- **GIVEN** a chosen model that answers with confidence `0.4` while `ai.threshold` is `0.70`
- **WHEN** a workload is called
- **THEN** one call SHALL be recorded under the returned call id with the outcome `low confidence`, its latency, tokens and cost
