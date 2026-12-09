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
