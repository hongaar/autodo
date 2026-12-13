## MODIFIED Requirements

### Requirement: CHT-002 The chat.respond workload
The `chat.respond` workload (with tools; sent to the chosen model, LLM-020) SHALL answer chat messages. Its request SHALL carry the scope's effective context, the newest messages that fit its context size, and the read tools and acting tools not `off` in the scope, each with name, description and input schema. Its answer SHALL be a reply, a list of tool calls and a confidence.

#### Scenario: CHT-002.a The workload is declared
- **WHEN** the workloads are listed
- **THEN** they SHALL include `chat.respond` as using tools

#### Scenario: CHT-002.b Tools that are off are not offered
- **GIVEN** `example.tag` at `off` in `Household` and `example.search` registered as a read tool
- **WHEN** a message is sent in a `Household` conversation
- **THEN** the request SHALL offer `example.search` and SHALL NOT offer `example.tag`
