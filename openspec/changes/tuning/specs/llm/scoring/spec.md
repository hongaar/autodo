## ADDED Requirements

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
