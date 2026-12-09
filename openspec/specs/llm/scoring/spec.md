# llm/scoring Specification

## Purpose

Measures how well each model does each workload, from every call, from synthetic eval sets and from a sampled
judge, so the router and the users can see which model is good enough for which job (ADR 0008).

## Requirements

### Requirement: MSC-001 Every call is measured
Every attempt on every model, local or not, SHALL be recorded with: the call id, the workload, the connection, the model id, the class, whether the output matched the schema, the confidence, the latency, the input and output tokens, the cost, whether it led to an escalation, and the outcome (`accepted`, `low confidence`, `escalated`, `invalid`, `unreachable`). No input or output text SHALL be stored. Each routed call SHALL return its call id to the caller.

#### Scenario: MSC-001.a A cascade is measured per attempt
- **GIVEN** a `local_first` call where a local model answers with low confidence and a `cloud_small` model is accepted
- **WHEN** the call completes
- **THEN** two attempts SHALL be recorded under the returned call id: the local one as `escalated` and the cloud one as `accepted`, each with its latency, tokens and cost

### Requirement: MSC-002 Eval sets and eval runs
Each workload SHALL ship a synthetic eval set: cases with an input and the expected values of named output fields. `Run evals` for a model on the scoreboard page SHALL run, as a recorded job (JOB-001), the eval sets of the workloads whose mode allows the model's class, through redaction and the egress log. It SHALL record per workload the accuracy (the share of cases whose named fields all match), the schema-valid rate and the median latency.

#### Scenario: MSC-002.a An eval run records accuracy
- **GIVEN** a `redact.entities` eval set of 5 cases and a local model that answers 4 of them correctly
- **WHEN** a user runs the evals for that model
- **THEN** the scoreboard SHALL show accuracy `0.80` for `redact.entities` on that model, with the time of the run, and the job log SHALL show the run

#### Scenario: MSC-002.b Eval runs respect the mode
- **GIVEN** a cloud model
- **WHEN** a user runs its evals
- **THEN** the eval sets of `local_only` workloads, including `redact.entities`, SHALL NOT be sent to it

### Requirement: MSC-003 Sampled judge
Each `local_first` or `cloud_only` workload SHALL have a judge sample rate (default `0.05`) on the workloads page. A sampled accepted call SHALL be sent, redacted as for the cloud and with its redacted output, to the first reachable `cloud_large` model other than the one that answered. Its rating (0 to 1) SHALL be recorded against the answering model. Judge requests SHALL be logged as workload `judge` and billed to the judged workload's budget. `local_only` workloads SHALL never be sampled.

#### Scenario: MSC-003.a A sampled call is judged
- **GIVEN** a `local_first` workload with sample rate `1.0`, and a reachable `cloud_large` model rating `0.9`
- **WHEN** the workload is called and a local model's answer is accepted
- **THEN** the judge SHALL receive the redacted input and output, the scoreboard SHALL show judge score `0.90` for the local model on that workload, and the egress log SHALL show a `judge` entry

#### Scenario: MSC-003.b `local_only` workloads are never judged
- **GIVEN** a `local_only` workload
- **WHEN** it is called 20 times
- **THEN** no judge request SHALL be sent and the sample rate SHALL NOT be offered on the workloads page

#### Scenario: MSC-003.c No judge available
- **GIVEN** a sampled call and no reachable `cloud_large` model, or a reached budget
- **WHEN** the call completes
- **THEN** the result SHALL be returned as usual and the judgement SHALL be recorded as `skipped` with its reason

### Requirement: MSC-004 Scoreboard
A scoreboard page SHALL show, for each workload and each model that has measurements for it: the latest eval accuracy and its time, the latest personal accuracy (MSC-007), the schema-valid rate, the median latency, the escalation rate, the mean judge score with the number of judgements, the user agreement rate with the number of outcomes (MSC-006), the number of calls, and the cost in the current month. Rates SHALL cover the last 30 days.

#### Scenario: MSC-004.a The scoreboard shows the measurements
- **GIVEN** 10 recorded attempts of one workload on one model, 9 of them schema-valid and 2 escalated, and two judgements of `0.8` and `1.0`
- **WHEN** a user opens the scoreboard
- **THEN** that row SHALL show 10 calls, schema-valid `90%`, escalation `20%` and judge `0.90 (2)`

#### Scenario: MSC-004.b Agreement is shown
- **GIVEN** 3 agreements and 1 disagreement for one model on one workload
- **WHEN** a user opens the scoreboard
- **THEN** that row SHALL show agreement `75% (4)`

### Requirement: MSC-005 Developer eval harness
A developer SHALL be able to run a workload's eval set against a model endpoint of their choosing from the repository, outside the app, and get the same accuracy, schema-valid rate and median latency per workload. The harness SHALL send only the synthetic eval sets, SHALL take the endpoint only from its explicit arguments, and SHALL NOT be part of the gate or CI.

#### Scenario: MSC-005.a Harness against a test server
- **GIVEN** a local test server speaking the OpenAI chat completions API
- **WHEN** a developer runs the harness for `redact.entities` with that server's URL and a model id
- **THEN** it SHALL print the case count, accuracy, schema-valid rate and median latency, and it SHALL exit with an error without contacting anything when no endpoint is given

### Requirement: MSC-006 User feedback is recorded against the model
When a user approves, edits, rejects or undoes an action that came from a workload call (ACT-007), corrects an item the assistant placed (SCP-006.b), or votes on a chat reply (CHT-007), the outcome SHALL be recorded against the call's accepted attempt: `agree` for an unedited approval or a thumbs up, `disagree` for an edit, a rejection, an undo, a correction or a thumbs down. Only the last outcome per call and user SHALL count. No input or output text SHALL be stored with it.

#### Scenario: MSC-006.a Approvals and undos
- **GIVEN** two actions that came from calls answered by the same local model on `scope.assign`
- **WHEN** a user approves the first unchanged and undoes the second
- **THEN** the scoreboard SHALL count one agreement and one disagreement for that model on `scope.assign`

### Requirement: MSC-007 Personal eval set
When a user's correction gives the right answer (an edited approval, a moved item the assistant placed) for output fields the workload names, a personal eval case SHALL be stored with the call's input and the corrected values. Cases SHALL be kept only in the encrypted data, never in a log, at most 200 per workload (oldest dropped), and be listed and deletable on the scoreboard. Eval runs (MSC-002) SHALL also run them, as the workload's policy allows, and record a separate `personal accuracy`.

#### Scenario: MSC-007.a A correction becomes a case
- **GIVEN** an item that `scope.assign` placed in `Household`
- **WHEN** `alex` moves it to `Example BV`
- **THEN** `scope.assign` SHALL have one personal eval case whose expected scope is `Example BV`

#### Scenario: MSC-007.b Eval runs report personal accuracy
- **GIVEN** 4 personal cases for `scope.assign` and a model that answers 3 of them correctly
- **WHEN** a user runs the evals for that model
- **THEN** the scoreboard SHALL show personal accuracy `0.75` for `scope.assign` on that model, apart from the synthetic accuracy

#### Scenario: MSC-007.c At most 200 cases
- **GIVEN** 200 personal cases for `scope.assign`
- **WHEN** another correction is made
- **THEN** there SHALL still be 200 cases, without the oldest

#### Scenario: MSC-007.d Personal cases follow the policy
- **GIVEN** a `local_only` workload with personal cases and a cloud model
- **WHEN** a user runs the evals for the cloud model
- **THEN** none of those cases SHALL be sent to it

### Requirement: MSC-008 Eval cases with known values
An eval case MAY list known values (RED-005). An eval run (MSC-002, MSC-005) SHALL run such a case twice, once with those values as known values and once without, and SHALL count it as correct only when both answers match.

#### Scenario: MSC-008.a A case with known values runs with and without them
- **GIVEN** a `chat.respond` eval case with the known value `my car` labelled `CAR` that expects the tool `subject.find`, and a cloud model that calls `subject.find` when it receives `my car` and no tool when it receives `[CAR_1]`
- **WHEN** a user runs the evals for that model
- **THEN** the model SHALL have received the case once with `my car` and once with `[CAR_1]`, and the case SHALL count as not correct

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
