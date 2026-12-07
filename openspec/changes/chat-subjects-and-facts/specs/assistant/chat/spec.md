## ADDED Requirements

### Requirement: CHT-016 Subjects in the chat context
After the scope's effective context, a `chat.respond` request SHALL list the subjects of the conversation's scope, its ancestors and its descendants that are not merged, each with its name, kind and id. The list SHALL hold at most 50 subjects and SHALL be left out first when the request is over the context size.

#### Scenario: CHT-016.a Subjects in the chat context
- **GIVEN** the scopes `Household` with child `Garden` and the separate scope `Example BV`, the subject `my car` of kind `car` in `Household`, `Old shed` of kind `building` in `Garden` and `Office van` of kind `car` in `Example BV`, no reachable local model and a reachable cloud model
- **WHEN** a message is sent in a `Household` conversation
- **THEN** the cloud model's context SHALL list `[CAR_1]` with kind `car` and the id of `my car`, and `[BUILDING_1]` with kind `building` and the id of `Old shed`, and SHALL NOT mention `Office van` or its placeholder

### Requirement: CHT-015 Plain replies
The instructions of `chat.respond` SHALL tell the model to answer in plain, everyday language, to refer to things by their names, and never to mention tool names, ids or placeholders in its reply. The `chat.respond` eval set SHALL hold, for each core tool offered in chat, a case whose message names a known subject and lists it as a known value (MSC-008).

#### Scenario: CHT-015.a The instructions ask for plain replies
- **WHEN** the `chat.respond` workload is declared and its eval set is loaded
- **THEN** its instructions SHALL ask for plain language and forbid tool names, ids and placeholders in the reply, and the eval set SHALL hold a case with a known value for each of `subject.find`, `subject.read`, `memory.search`, `fact.add` and `fact.remove`
