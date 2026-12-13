## MODIFIED Requirements

### Requirement: MTR-003 The mail.triage workload
The `mail.triage` workload SHALL be declared by the `mail` module (LLM-001) and sent to the chosen model (LLM-020). It SHALL ship a synthetic eval set covering every category, for the developer harness (MSC-005).

#### Scenario: MTR-003.a The workload is declared
- **WHEN** the workloads are listed
- **THEN** `mail.triage` SHALL be there with its input and output schema

#### Scenario: MTR-003.b The eval set covers every category
- **WHEN** a developer runs the harness for `mail.triage`
- **THEN** its eval set SHALL be run, and it SHALL hold at least 3 synthetic cases of each of `noise`, `fyi`, `action` and `document`

### Requirement: MTR-008 Correcting the category
A user SHALL be able to change a mail's category. The change SHALL be recorded:
- as an episode `corrected` in the mail's scope (MEM-003)
- as feedback on the call (MSC-006)
- as an example of `mail.triage` in the mail's scope (TUN-004)

The mail's pending mailbox proposals SHALL be replaced by those of the new category. Applied actions SHALL
stay; a user puts them back from the receipt (ACT-011).

#### Scenario: MTR-008.a A corrected category
- **GIVEN** a mail from `news@shop.example` triaged `noise` by a local model, with pending proposals to mark it read and move it to the noise folder
- **WHEN** `alex` sets its category to `action`
- **THEN** the mail's scope SHALL get an episode `corrected` naming the mail, the call SHALL record `disagree` by `alex`, the scope SHALL have an example of `mail.triage` with that sender, the mail's subject and `action`, the two proposals SHALL be `rejected`, and the proposals of `action` SHALL be pending
