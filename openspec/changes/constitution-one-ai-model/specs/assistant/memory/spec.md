## MODIFIED Requirements

### Requirement: MEM-004 Sensitive facts never enter a prompt
A sensitive fact SHALL never be put into any model request, for any workload, models on this computer included. It SHALL be shown in the UI. A fact whose text contains a hard identifier that the redaction pattern rules detect (RED-001) SHALL be stored as sensitive, whatever the source asked for, and a user SHALL NOT be able to clear the flag while the text contains one.

#### Scenario: MEM-004.a Sensitive facts are left out
- **GIVEN** the scope `Household` with the sensitive fact `Alarm code is 4321` and the fact `Bin day is Tuesday`
- **WHEN** any workload is called with the effective context of `Household`, with a chosen model on this computer as well as an online one
- **THEN** no request SHALL contain `Alarm code is 4321`, and every request SHALL contain `Bin day is Tuesday`

#### Scenario: MEM-004.b Identifiers make a fact sensitive
- **WHEN** a user adds a fact whose text holds a valid IBAN generated for the test, without marking it sensitive
- **THEN** the fact SHALL be stored as sensitive, and an attempt to clear the flag SHALL be refused with the reason `contains an identifier`

### Requirement: MEM-005 The memory.update workload
The `memory.update` workload SHALL propose added, changed or removed facts, rules and charters. A daily `memory-update` job SHALL call it for each scope with episodes newer than its last run, with those episodes and the scope's context, facts and rules. Each proposal, with its reason and episodes, SHALL go to the `memory.change` tool (MEM-007). Waiting calls SHALL retry at the next run.

#### Scenario: MEM-005.a Proposals wait for a user
- **GIVEN** the scope `Example BV` with `memory.change` at its default level `suggest`, one correction episode since the last run, and a fake model that proposes the rule `Invoices from example.com belong to Example BV`
- **WHEN** the `memory-update` job runs
- **THEN** a `memory.change` proposal SHALL wait in `Example BV` with its reason and the episode, and no rule SHALL be added yet

#### Scenario: MEM-005.b No new episodes, no call
- **GIVEN** no scope with episodes newer than its last run
- **WHEN** the `memory-update` job runs
- **THEN** no model SHALL be called, and the run SHALL report that there was nothing to do
