## MODIFIED Requirements

### Requirement: MEM-002 Rules and preferences
A rule SHALL be an item with a text of at most 1000 characters, a scope, a source as for facts, and a pinned
flag. A rule MAY be for one workload. Rules state preferences and standing instructions, for example
`Newsletters from example.com are noise`. They are context for workloads and SHALL never be executed as code.
A rule for one workload SHALL be part of that workload's requests only, and the memory page SHALL show which
workload it is for.

#### Scenario: MEM-002.a A user adds a rule
- **WHEN** `alex` adds the rule `Invoices from example.com belong to Example BV` to `Household`
- **THEN** the rule SHALL belong to `Household` with source `user`, and the next effective context of `Household` SHALL contain it

#### Scenario: MEM-002.b A rule for one workload
- **GIVEN** in `Household` the rule `Parcel updates are noise` for `mail.triage`
- **WHEN** a mail in `Household` is triaged, and an item in `Household` is placed with `scope.assign`
- **THEN** the `mail.triage` request SHALL carry the rule, the `scope.assign` request SHALL NOT, and the memory page SHALL show the rule with `mail.triage`
