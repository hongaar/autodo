## MODIFIED Requirements

### Requirement: LLM-009 Egress log
Every request sent to a model that is not `local` SHALL be logged, whatever its outcome, with: time, actor, instance, connection and host, model id, workload, names of the input fields sent, SHA-256 of the request body sent, tokens, cost, duration, outcome, whether entities were redacted, and how many values were replaced by placeholders before sending. No input or output text SHALL be stored. An egress log page SHALL list the entries newest first, with filters by workload and by connection.

#### Scenario: LLM-009.a A cloud call is logged
- **WHEN** a workload sends the input fields `subject` and `body` to `cloud-small` and gets an answer
- **THEN** the egress log SHALL show one entry naming `cloud-small`, its host, the model id, the workload, the fields `subject, body`, the SHA-256 of the body sent, the tokens, the cost, the duration and `ok`

#### Scenario: LLM-009.b No payloads are kept
- **GIVEN** a cloud call whose input held the text `synthetic-marker-7f3a`
- **WHEN** the database and the egress log page are searched for `synthetic-marker-7f3a`
- **THEN** it SHALL NOT be found

#### Scenario: LLM-009.c Local calls are not egress
- **WHEN** a workload is answered by a `local` model only
- **THEN** the egress log SHALL have no entry for it, while its measurements SHALL still be recorded (MSC-001)

#### Scenario: LLM-009.d The count of masked values
- **GIVEN** an input holding two different IBANs
- **WHEN** a workload sends it to a cloud model
- **THEN** the egress log entry SHALL record 2 masked values, and neither IBAN
