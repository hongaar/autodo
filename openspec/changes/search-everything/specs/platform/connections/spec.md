## ADDED Requirements

### Requirement: CON-015 Embedding models
A user SHALL be able to mark an `openai_compatible` model connection as an embedding model, used for searching by meaning. An embedding connection SHALL be a candidate only for embedding workloads (LLM-018), SHALL NOT be offered in a conversation (CHT-012), and SHALL be listed as such. Its test (CON-005) SHALL embed one short text and show the vector length. An `anthropic` connection SHALL NOT be marked as an embedding model.

#### Scenario: CON-015.a Adding a local embedding model
- **WHEN** a user adds `laptop-embed` of kind `openai_compatible` with base URL `http://host.containers.internal:11434/v1`, model `embed-local`, class `local`, marked as an embedding model, and tests it against a server that answers vectors of length 768
- **THEN** the connections page SHALL list it as an embedding model tied to this instance, with `reachable` and the vector length `768`

#### Scenario: CON-015.b Anthropic cannot embed
- **WHEN** a user submits an `anthropic` connection marked as an embedding model
- **THEN** the page SHALL say that this kind of connection cannot be used for searching by meaning, and nothing SHALL be stored

#### Scenario: CON-015.c Not offered in chat
- **GIVEN** `local-chat` and the embedding model `laptop-embed`
- **WHEN** a user opens the model choice of a conversation
- **THEN** it SHALL offer Auto and `local-chat`, and SHALL NOT offer `laptop-embed`
