## ADDED Requirements

### Requirement: CHT-016 Subjects in the chat context
After the scope's effective context, a `chat.respond` request SHALL list the subjects of the instance that are not merged, each with its name, kind, scope and id: those of the conversation's scope first, then of its ancestors nearest first, then the rest by scope and name. The list SHALL hold at most 50 subjects and SHALL be left out first when the request is over the context size.

#### Scenario: CHT-016.a Subjects in the chat context
- **GIVEN** the scopes `Household` with child `Garden` and the separate scope `Example BV`, the subject `my car` of kind `car` in `Household`, `Old shed` of kind `building` in `Garden` and `Office van` of kind `car` in `Example BV`, no reachable local model and a reachable cloud model
- **WHEN** a message is sent in a `Household` conversation
- **THEN** the cloud model's context SHALL list, in this order, a placeholder for `my car` with kind `car`, scope `Household` and its id, one for `Old shed` with kind `building`, scope `Garden` and its id, and one for `Office van` with kind `car`, scope `Example BV` and its id, and SHALL NOT contain any of the three names

### Requirement: CHT-015 Plain replies
The instructions of `chat.respond` SHALL tell the model to answer in plain, everyday language, to refer to things by their names, and never to mention tool names, ids or placeholders in its reply. The `chat.respond` eval set SHALL hold, for each core tool offered in chat, a case whose message names a known subject and lists it as a known value (MSC-008).

#### Scenario: CHT-015.a The instructions ask for plain replies
- **WHEN** the `chat.respond` workload is declared and its eval set is loaded
- **THEN** its instructions SHALL ask for plain language and forbid tool names, ids and placeholders in the reply, and the eval set SHALL hold a case with a known value for each of `subject.find`, `subject.read`, `memory.search`, `fact.add` and `fact.remove`
