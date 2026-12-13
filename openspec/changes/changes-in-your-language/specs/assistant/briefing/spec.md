## ADDED Requirements

### Requirement: BRF-017 A proposal in the user's words
The card of a proposed action (ACT-008) SHALL ask in the user's language whether autodo may do it, naming what it
is about. The server SHALL send the kind of action and its facts, not the sentence.

#### Scenario: BRF-017.a A proposed action in the user's language
- **GIVEN** the language `nl` and a proposal to add the todo `Pay the rent`
- **WHEN** a user opens Today
- **THEN** its card SHALL ask in Dutch whether to add the todo `Pay the rent`
