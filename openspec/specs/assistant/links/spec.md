# assistant/links Specification

## Purpose

Typed edges between any two items (ADR 0010, ADR 0011): mail to document, document to contract, an item to the
subjects it is about, a person to the house they live at. Links cross scopes, can be proposed and confirmed,
and show on every item's page.

## Requirements

### Requirement: LNK-001 Link types are declared
Each link type SHALL be declared with a name, a description, and the item kinds allowed at each end, or any kind. Core SHALL declare `about` (any item to a subject) and the subject-to-subject types `owns`, `lives_at`, `leases` and `member_of`. Modules MAY declare more. A link of an undeclared type, or whose ends do not have the allowed kinds, SHALL be refused.

#### Scenario: LNK-001.a Types are checked
- **GIVEN** a memory fact and a subject
- **WHEN** a link `owns` from the fact to the subject is created, or a link of the undeclared type `likes`
- **THEN** both SHALL be refused naming the type, and no link SHALL exist

### Requirement: LNK-002 Links
A link SHALL connect two different items with a type, a confidence between 0 and 1, the actor that created it and a state, `confirmed` or `proposed`. The ends MAY belong to different scopes. Creating a link that exists already with the same ends and type SHALL return the existing one. Links SHALL be created and removed through the `internal` tools `link.create` and `link.remove` (default level `act`), each the other's inverse.

#### Scenario: LNK-002.a Links cross scopes
- **GIVEN** an item in `Household` and a subject in `Example BV`
- **WHEN** the assistant creates an `about` link between them
- **THEN** the link SHALL exist, and both items SHALL keep their own scopes

#### Scenario: LNK-002.b No duplicates
- **WHEN** the same `about` link is created twice
- **THEN** one link SHALL exist

#### Scenario: LNK-002.c Undoing a link
- **GIVEN** an applied `link.create` action
- **WHEN** a user undoes it
- **THEN** the link SHALL no longer exist

### Requirement: LNK-003 Proposed and confirmed links
A link created below the confidence threshold of the workload that proposed it SHALL be `proposed`. A user SHALL be able to confirm or remove a proposed link on the item page. A deterministic matcher that a module registers SHALL be able to confirm a link, which SHALL record the matcher's name. Proposed links SHALL be shown apart from confirmed ones.

#### Scenario: LNK-003.a A user confirms a proposed link
- **GIVEN** a proposed `about` link with confidence `0.5`
- **WHEN** `alex` confirms it on the item page
- **THEN** it SHALL be `confirmed`, and the audit log SHALL record it with actor `user:alex`

#### Scenario: LNK-003.b A matcher confirms a link
- **GIVEN** a proposed link and a test matcher `example.exact` that accepts it
- **WHEN** the matchers run on that link
- **THEN** it SHALL be `confirmed` with the matcher `example.exact`

### Requirement: LNK-004 Item pages show links
Every item SHALL have a page that shows its kind, scope, source and creator, its links in both directions grouped by type with the other item's title and scope, and the actions recorded on it. Links to a merged subject SHALL show the subject it was merged into (SBJ-006).

#### Scenario: LNK-004.a Both directions are shown
- **GIVEN** a fact with an `about` link to the subject `Jan Jansen`
- **WHEN** a user opens the fact's page and the subject's page
- **THEN** the fact's page SHALL list `about: Jan Jansen` with its scope, and the subject's page SHALL list the fact under the incoming `about` links
