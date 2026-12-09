## MODIFIED Requirements

### Requirement: CHT-001 A chat panel on every page
Every page after login SHALL offer a chat panel, shown as a side panel (CHT-008). It SHALL be scoped to the scope of the page, else to the scope the user chose last, else to the default area (SCP-011). Each conversation SHALL be an item in its scope (SCP-006), kept with its messages, and listed on a conversations page from which it can be continued.

#### Scenario: CHT-001.a The panel follows the page's scope
- **GIVEN** the scopes `Household` and `Example BV`
- **WHEN** a user opens the chat panel on the page of `Example BV` and sends a message
- **THEN** the conversation SHALL belong to `Example BV`, and the model request SHALL carry the effective context of `Example BV`

#### Scenario: CHT-001.b Conversations are kept
- **GIVEN** a conversation of two messages in `Household`
- **WHEN** a user opens the conversations page and continues it
- **THEN** the earlier messages SHALL be shown, and the next request SHALL include them

### Requirement: CHT-016 Subjects in the chat context
After the scope's effective context, a `chat.respond` request SHALL list the subjects of the instance that are not merged, each with its name, kind, scope and id: those of the conversation's scope first, then the rest by scope and name. The list SHALL hold at most 50 subjects and SHALL be left out first when the request is over the context size.

#### Scenario: CHT-016.a Subjects in the chat context
- **GIVEN** the areas `Household`, `Garden` and `Example BV`, the subject `my car` of kind `car` in `Household`, `Old shed` of kind `building` in `Garden` and `Office van` of kind `car` in `Example BV`, no reachable local model and a reachable cloud model
- **WHEN** a message is sent in a `Household` conversation
- **THEN** the cloud model's context SHALL list, in this order, a placeholder for `my car` with kind `car`, scope `Household` and its id, one for `Office van` with kind `car`, scope `Example BV` and its id, and one for `Old shed` with kind `building`, scope `Garden` and its id, and SHALL NOT contain any of the three names
