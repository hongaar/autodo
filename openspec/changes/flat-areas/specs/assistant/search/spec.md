## ADDED Requirements

### Requirement: SRH-018 Facets
A search MAY be narrowed by kind, by area and by subject, which SHALL keep the subject, the facts and deadlines anchored to it, and every item linked `about` it (LNK-001). With no text and at least one facet, a search SHALL list everything the facets keep, newest first. A search SHALL give the number of its results per kind, per scope and per subject.

#### Scenario: SRH-018.a Everything about a subject
- **GIVEN** the subject `Example house` with the fact `Roof checked in 2026` and the deadline fact `example.expiry` `2027-03-01`, the document `Roof repair quote` and the todo `Call the roofer` both `about` `Example house`, and the document `Roof of the shed` about no subject
- **WHEN** a user searches for `roof` narrowed to the subject `Example house`
- **THEN** the results SHALL hold the fact, the document `Roof repair quote` and the todo, and SHALL NOT hold `Roof of the shed`
- **AND WHEN** the same subject facet is used with no text
- **THEN** the results SHALL also hold the subject itself and the deadline

#### Scenario: SRH-018.b An area facet keeps only that area
- **GIVEN** the todo `Water the plants` in `Garden` and the todo `Water bill` in `Example BV`
- **WHEN** a user searches for `water` narrowed to `Garden`
- **THEN** the results SHALL hold `Water the plants` and SHALL NOT hold `Water bill`

#### Scenario: SRH-018.c Counts per facet
- **GIVEN** in `Household` two documents and one todo matching `permit`, and in `Example BV` one todo matching it
- **WHEN** a user searches for `permit`
- **THEN** the counts SHALL be `document` 2 and `todo` 2, and `Household` 3 and `Example BV` 1

## MODIFIED Requirements

### Requirement: SRH-006 The search.find read tool
The read tool `search.find` SHALL take a text and optional kind, scope and subject, and return at most 20 results, each with its kind, item id, title, scope, any date and state, the subject of a fact or deadline, the sender of a mail, and at most 200 characters of matching text, never a whole file's text. Results in the call's area SHALL come first, each group in ranking order.

#### Scenario: SRH-006.a Chat finds a document filed in an earlier conversation
- **GIVEN** the document `Example Plumbing invoice` filed in `Household` from an earlier conversation, and a fake model that calls `search.find` with `plumbing` and then replies `Found it`
- **WHEN** a user sends a message in a new `Household` conversation
- **THEN** the second request SHALL contain the document's id, title and scope, and the panel SHALL show `Found it`

#### Scenario: SRH-006.b Results are short and ordered by area
- **GIVEN** a document in `Example BV` and a todo in `Household`, both matching `permit`, and a document in `Household` whose file text matching `permit` is 5,000 characters long
- **WHEN** `search.find` is called for `Household` with `permit`
- **THEN** the results from `Household` SHALL come before the one from `Example BV`, and no result SHALL hold more than 200 characters of text

#### Scenario: SRH-006.c Chat finds a mail
- **GIVEN** a mail in `Household` from `plumber@example.com` with the subject `Your appointment`, whose text holds `boiler service` and is 5,000 characters long, and a fake model that calls `search.find` with `boiler` and then replies `Found it`
- **WHEN** a user sends a message in a `Household` conversation
- **THEN** the second request SHALL contain the mail's id, subject, sender and scope, and SHALL NOT contain more than 200 characters of its text

## REMOVED Requirements

### Requirement: SRH-004 Facets
**Reason**: areas are a flat list (change `flat-areas`); an area facet no longer includes areas inside it.
**Migration**: replaced by SRH-018. Existing data is not carried over: before v1.0.0, an instance is installed fresh.
