## MODIFIED Requirements

### Requirement: MEM-002 Rules and preferences
A rule SHALL be an item with a text of at most 1000 characters, a scope, a source as for facts, a pinned flag, and optionally the one AI task it is for. Rules state preferences and standing instructions, for example `Newsletters from example.com are noise`. They are context for workloads and SHALL never be executed as code. A rule for one AI task SHALL be in the effective context of that workload only, and the memory page SHALL show which task it is for.

#### Scenario: MEM-002.a A user adds a rule
- **WHEN** `alex` adds the rule `Invoices from example.com belong to Example BV` to `Household`
- **THEN** the rule SHALL belong to `Household` with source `user`, and the next effective context of `Household` SHALL contain it

#### Scenario: MEM-002.b A rule for one AI task
- **GIVEN** the rule `Shipping notifications are noise` in `Household` for sorting mail
- **WHEN** a mail in `Household` is triaged, and a chat message in `Household` is answered
- **THEN** the `mail.triage` request SHALL contain the rule, the chat request SHALL NOT, and the memory page SHALL show the rule as being for sorting mail
