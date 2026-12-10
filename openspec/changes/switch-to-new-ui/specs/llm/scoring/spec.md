## MODIFIED Requirements

### Requirement: MSC-002 Eval sets and eval runs
Each workload SHALL ship a synthetic eval set: cases with an input and the expected values of named output fields. An eval run for a model SHALL run, as a recorded job (JOB-001), the eval sets of the workloads whose mode allows the model's class, through redaction and the egress log. It SHALL record per workload the accuracy (the share of cases whose named fields all match), the schema-valid rate and the median latency.

#### Scenario: MSC-002.a An eval run records accuracy
- **GIVEN** a `redact.entities` eval set of 5 cases and a local model that answers 4 of them correctly
- **WHEN** a user runs the evals for that model
- **THEN** accuracy `0.80` SHALL be recorded for `redact.entities` on that model, with the time of the run, and the job log SHALL hold the run

#### Scenario: MSC-002.b Eval runs respect the mode
- **GIVEN** a cloud model
- **WHEN** a user runs its evals
- **THEN** the eval sets of `local_only` workloads, including `redact.entities`, SHALL NOT be sent to it

### Requirement: MSC-003 Sampled judge
Each `local_first` or `cloud_only` workload SHALL have a judge sample rate, `ai.judge_rate` (default `0.05`). A sampled accepted call SHALL be sent, redacted as for the cloud and with its redacted output, to the first reachable `cloud_large` model other than the one that answered. Its rating (0 to 1) SHALL be recorded against the answering model. Judge requests SHALL be logged as workload `judge` and billed to the judged workload's budget. `local_only` workloads SHALL never be sampled.

#### Scenario: MSC-003.a A sampled call is judged
- **GIVEN** a `local_first` workload with sample rate `1.0`, and a reachable `cloud_large` model rating `0.9`
- **WHEN** the workload is called and a local model's answer is accepted
- **THEN** the judge SHALL receive the redacted input and output, judge score `0.90` SHALL be recorded for the local model on that workload, and the egress log SHALL hold a `judge` entry

#### Scenario: MSC-003.b `local_only` workloads are never judged
- **GIVEN** a `local_only` workload
- **WHEN** it is called 20 times
- **THEN** no judge request SHALL be sent

#### Scenario: MSC-003.c No judge available
- **GIVEN** a sampled call and no reachable `cloud_large` model, or a reached budget
- **WHEN** the call completes
- **THEN** the result SHALL be returned as usual and the judgement SHALL be recorded as `skipped` with its reason

## REMOVED Requirements

### Requirement: MSC-004 Scoreboard
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Not replaced in this change: the measurements of MSC-001 to MSC-007 are kept, and Connections shows how much each model is used. A scoreboard screen is a Backlog issue.

