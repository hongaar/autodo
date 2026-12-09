## MODIFIED Requirements

### Requirement: SRH-006 The search.find read tool
The read tool `search.find` SHALL take a text and optional kind, scope and subject, and return at most 20 results, each with its kind, item id, title, scope, any date and state, the subject of a fact or deadline, the sender of a mail, and at most 200 characters of matching text, never a whole file's text. Results in the call's scope, its ancestors and the scopes inside it SHALL come first, each group in ranking order.

#### Scenario: SRH-006.a Chat finds a document filed in an earlier conversation
- **GIVEN** the document `Example Plumbing invoice` filed in `Household` from an earlier conversation, and a fake model that calls `search.find` with `plumbing` and then replies `Found it`
- **WHEN** a user sends a message in a new `Household` conversation
- **THEN** the second request SHALL contain the document's id, title and scope, and the panel SHALL show `Found it`

#### Scenario: SRH-006.b Results are short and ordered by area
- **GIVEN** a document in `Example BV` and a todo in `Garden`, inside `Household`, both matching `permit`, and a document in `Household` whose file text matching `permit` is 5,000 characters long
- **WHEN** `search.find` is called for `Household` with `permit`
- **THEN** the results from `Household` and `Garden` SHALL come before the one from `Example BV`, and no result SHALL hold more than 200 characters of text

#### Scenario: SRH-006.c Chat finds a mail
- **GIVEN** a mail in `Household` from `info@plumbing.example.com` with the subject `Your appointment`, whose text holds `boiler service` and is 5,000 characters long, and a fake model that calls `search.find` with `boiler` and then replies `Found it`
- **WHEN** a user sends a message in a `Household` conversation
- **THEN** the second request SHALL contain the mail's id, subject, sender and scope, and SHALL NOT contain more than 200 characters of its text

## ADDED Requirements

### Requirement: SRH-010 Conversations are found by their user only
A conversation SHALL be found, on the search page and by `search.find`, only by the user it belongs to, as its history is (CHT-009), and counted in the facets only for that user. `search.find` SHALL NOT return the conversation it is called from.

#### Scenario: SRH-010.a Another user's conversation is not found
- **GIVEN** the user `alice`'s conversation `Lease questions` and the user `bob`'s conversation `Lease renewal`, both in `Household`
- **WHEN** `alice` searches for `lease` on the search page
- **THEN** the results SHALL hold `Lease questions`, SHALL NOT hold `Lease renewal`, and the count for `conversation` SHALL be 1

#### Scenario: SRH-010.b The current conversation is left out
- **GIVEN** the user's conversation `Lease questions` in `Household`, and a new conversation in which the user writes `lease` and a fake model calls `search.find` with `lease`
- **WHEN** the tool result is sent to the model
- **THEN** it SHALL hold `Lease questions` and SHALL NOT hold the conversation it was called from

### Requirement: SRH-011 What a mail puts in the index
A mail's entry SHALL hold its text as shown on its page (MIN-008) and the names of its attachments, and SHALL NOT hold HTML markup, the raw message or attachment contents. Its vector SHALL be made, as any item's (SRH-009), from its subject, its sender and the first 2,000 characters of that text, the same summary its triage request carries (MTR-002).

#### Scenario: SRH-011.a What a mail puts in the index and the vector
- **GIVEN** a mail with an HTML part only, holding the link `https://tracker.example.com/p.gif` and a text of 5,000 characters, and the attachment `invoice-2027-001.pdf` whose contents hold `ATTACHMENTWORD`
- **WHEN** it is indexed and `search-embed` runs
- **THEN** searching for `invoice-2027-001` SHALL find the mail, searching for `ATTACHMENTWORD` and for `tracker` SHALL NOT, and the embedding model SHALL receive the mail's subject, sender and the first 2,000 characters of its text, and no HTML markup

### Requirement: SRH-012 Mail, history and conversations are searched
The index (SRH-001) SHALL also hold every mail (subject, sender, recipients, date, attachment names and its text, SRH-011), every memory episode (what, why, actor and outcome, in its scope, MEM-003) and every conversation (title, and the text of the user's and the assistant's messages, never tool events). The search page SHALL label them `Mail`, `History` and `Conversation`, and link a mail to its page, an episode to the history on its scope's memory page, and a conversation to the conversation.

#### Scenario: SRH-012.a Text of a mail is found
- **GIVEN** a mail in `Household` from `info@plumbing.example.com` with the subject `Your appointment`, whose text holds `boiler service`
- **WHEN** a user searches for `boiler`, then for `plumbing`
- **THEN** each search SHALL find the mail as `mail`, with its subject as title, its scope and its date

#### Scenario: SRH-012.b An episode is found
- **GIVEN** in `Example BV` the episode of a correction that moved the document `Example invoice` with the reason `Office supplies belong to the business`
- **WHEN** a user searches for `office supplies`
- **THEN** the results SHALL hold the episode as `episode`, with scope `Example BV` and its date

#### Scenario: SRH-012.c A conversation is found
- **GIVEN** the user's conversation `Lease questions` in `Household`, in which the assistant replied `The notice period is three months`
- **WHEN** the user searches for `notice period`
- **THEN** the results SHALL hold the conversation as `conversation`, with its title and scope

#### Scenario: SRH-012.d Mail, history and conversations on the search page
- **GIVEN** in `Household` a mail with the subject `Permit approved`, the episode of a rejected proposal with the reason `permit is handled by hand`, and the user's conversation `Permit renewal`
- **WHEN** the user searches for `permit` on the search page
- **THEN** the page SHALL list the mail labelled `Mail` linking to its page, the episode labelled `History` linking to the history on the memory page of `Household`, and the conversation labelled `Conversation` linking to it
