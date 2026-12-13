## ADDED Requirements

### Requirement: LNG-011 Eval sets and the name finder cover Dutch
The eval sets of `mail.triage`, `mail.extract_actions` and `chat.respond`, and the synthetic redaction set of the name finder (RED-009), SHALL each include synthetic Dutch cases, marked with their language. An eval case SHALL be run with the language sentence of its own language (LNG-003). The developer harness (MSC-005) SHALL print the accuracy per language for a workload whose eval set has cases in both.

#### Scenario: LNG-011.a Dutch cases exist
- **WHEN** the test suite loads the packaged eval sets and the redaction set
- **THEN** each of `mail.triage`, `mail.extract_actions` and `chat.respond` SHALL have at least three cases marked `nl` and three marked `en`, the redaction set SHALL have at least 50 of each, and every value in them SHALL pass the synthetic-fixture lint

#### Scenario: LNG-011.b Accuracy per language
- **GIVEN** a test server that answers every English `mail.triage` case correctly and one of three Dutch cases
- **WHEN** a developer runs the harness for `mail.triage` against it
- **THEN** it SHALL print the overall accuracy and, per language, `English 1.00` and `Nederlands 0.33`

## MODIFIED Requirements

### Requirement: LNG-003 The assistant writes in the instance language
A workload that writes text for people (such as `chat.respond`, `mail.triage`, `mail.extract_actions`, `memory.update`) SHALL get one fixed sentence naming the instance language in its instructions, and SHALL write its reply, reasons, todo titles, facts and rules in it. Other workloads SHALL NOT get the sentence. It SHALL pass through redaction and the egress log like the rest of the instructions. Stored texts SHALL NOT be rewritten when the language changes.

#### Scenario: LNG-003.a The language travels with the request
- **GIVEN** a Dutch instance and a fake model connection
- **WHEN** a user sends a chat message, and a synthetic mail is triaged, and `scope.assign` is called
- **THEN** the instructions of the first two requests SHALL contain the Dutch-language sentence, the `scope.assign` request SHALL NOT, and the egress log SHALL record the calls as before

#### Scenario: LNG-003.b A language change keeps stored texts
- **GIVEN** a Dutch instance with a todo `Factuur betalen` created from mail and a chat reply in Dutch
- **WHEN** a user switches the instance to English and a new mail is triaged
- **THEN** the old todo and chat reply SHALL be unchanged, and the new request SHALL carry the English-language sentence

## REMOVED Requirements

### Requirement: LNG-004 Eval sets cover Dutch
**Reason**: It covered in-app eval runs and the `redact.entities` workload, which go. LNG-011 covers the eval sets, the harness and the name finder's Dutch cases.
**Migration**: None.
