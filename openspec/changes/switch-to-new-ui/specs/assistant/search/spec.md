## MODIFIED Requirements

### Requirement: SRH-006 The search.find read tool
The read tool `search.find` SHALL take a text and optional kind, scope and subject, and return at most 20 results, each with its kind, item id, title, scope, any date and state, the subject of a fact or deadline, the sender of a mail, and at most 200 characters of matching text, never a whole file's text. Results in the call's area SHALL come first, each group in ranking order.

#### Scenario: SRH-006.a Chat finds a document filed in an earlier conversation
- **GIVEN** the document `Example Plumbing invoice` filed in `Household` from an earlier conversation, and a fake model that calls `search.find` with `plumbing` and then replies `Found it`
- **WHEN** a user asks a question with `Household` in view
- **THEN** the second request SHALL contain the document's id, title and scope, and the reply SHALL be `Found it`

#### Scenario: SRH-006.b Results are short and ordered by area
- **GIVEN** a document in `Example BV` and a todo in `Household`, both matching `permit`, and a document in `Household` whose file text matching `permit` is 5,000 characters long
- **WHEN** `search.find` is called for `Household` with `permit`
- **THEN** the results from `Household` SHALL come before the one from `Example BV`, and no result SHALL hold more than 200 characters of text

#### Scenario: SRH-006.c Chat finds a mail
- **GIVEN** a mail in `Household` from `plumber@example.com` with the subject `Your appointment`, whose text holds `boiler service` and is 5,000 characters long, and a fake model that calls `search.find` with `boiler` and then replies `Found it`
- **WHEN** a user asks a question with `Household` in view
- **THEN** the second request SHALL contain the mail's id, subject, sender and scope, and SHALL NOT contain more than 200 characters of its text

### Requirement: SRH-007 Sensitive facts in search
A sensitive fact (MEM-004, SBJ-004) SHALL never be in the result of `search.find`, nor counted in its facets. Find SHALL show a sensitive fact, marked as sensitive, to a logged-in user.

#### Scenario: SRH-007.a Sensitive facts stay out of the tool
- **GIVEN** in `Household` the sensitive fact `Alarm code is 4321` and the fact `Alarm serviced in May`
- **WHEN** `search.find` is called for `Household` with `alarm`
- **THEN** the result SHALL hold `Alarm serviced in May`, SHALL NOT contain `4321`, and its count for `fact` SHALL be 1

#### Scenario: SRH-007.b The page shows sensitive facts marked
- **GIVEN** the same facts
- **WHEN** a user searches for `alarm` in Find
- **THEN** both facts SHALL be listed, and `Alarm code is 4321` SHALL be marked as sensitive

### Requirement: SRH-008 Search by meaning
A search with text SHALL also embed the text through the workload `index.embed` (LLM-018) and find the items whose stored vectors from the same model are closest to it, at most 50, above a similarity floor. It SHALL merge them with the keyword results (SRH-003) into one ranking, an item matching both counting once. When the embedding call waits or fails, the search SHALL give the keyword results only, and say that searching by meaning is unavailable and why.

#### Scenario: SRH-008.a A document found by meaning
- **GIVEN** the document `Policy for the family vehicle`, and a fake embedding model that puts `car insurance` close to it and far from the todo `Water the plants`
- **WHEN** a user searches for `car insurance`
- **THEN** the results SHALL hold the document, though no word of it starts with `car` or `insurance`, and SHALL NOT hold the todo

#### Scenario: SRH-008.b No embedding model
- **GIVEN** the document `Example Plumbing invoice` and no embedding model connection
- **WHEN** a user searches for `plumbing`
- **THEN** the results SHALL hold the document and say that searching by meaning is unavailable because no model for it is set up, and no provider SHALL be contacted

### Requirement: SRH-010 Conversations are found by their user only
A conversation SHALL be found, in Find and by `search.find`, only by the user it belongs to, and counted in the facets only for that user. `search.find` SHALL NOT return the conversation it is called from.

#### Scenario: SRH-010.a Another user's conversation is not found
- **GIVEN** the user `alice`'s conversation `Lease questions` and the user `bob`'s conversation `Lease renewal`, both in `Household`
- **WHEN** `alice` searches for `lease`
- **THEN** the results SHALL hold `Lease questions`, SHALL NOT hold `Lease renewal`, and the count for `conversation` SHALL be 1

#### Scenario: SRH-010.b The current conversation is left out
- **GIVEN** the user's conversation `Lease questions` in `Household`, and a new conversation in which the user writes `lease` and a fake model calls `search.find` with `lease`
- **WHEN** the tool result is sent to the model
- **THEN** it SHALL hold `Lease questions` and SHALL NOT hold the conversation it was called from

### Requirement: SRH-011 What a mail puts in the index
A mail's entry SHALL hold its text as shown in Mail (MTR-022) and the names of its attachments, and SHALL NOT hold HTML markup, the raw message or attachment contents. Its vector SHALL be made, as any item's (SRH-009), from its subject, its sender and the first 2,000 characters of that text, the same summary its triage request carries (MTR-002).

#### Scenario: SRH-011.a What a mail puts in the index and the vector
- **GIVEN** a mail with an HTML part only, holding the link `https://tracker.example.com/p.gif` and a text of 5,000 characters, and the attachment `invoice-2027-001.pdf` whose contents hold `ATTACHMENTWORD`
- **WHEN** it is indexed and `search-embed` runs
- **THEN** searching for `invoice-2027-001` SHALL find the mail, searching for `ATTACHMENTWORD` and for `tracker` SHALL NOT, and the embedding model SHALL receive the mail's subject, sender and the first 2,000 characters of its text, and no HTML markup

### Requirement: SRH-012 Mail, history and conversations are searched
The index (SRH-001) SHALL also hold every mail (subject, sender, recipients, date, attachment names and its text, SRH-011), every memory episode (what, why, actor and outcome, in its scope, MEM-003) and every conversation (title, and the text of the user's and the assistant's messages, never tool events). Find SHALL label them `Mail`, `History` and `Conversation`.

#### Scenario: SRH-012.a Text of a mail is found
- **GIVEN** a mail in `Household` from `plumber@example.com` with the subject `Your appointment`, whose text holds `boiler service`
- **WHEN** a user searches for `boiler`, then for `plumber`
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
- **WHEN** the user searches for `permit` in Find
- **THEN** Find SHALL list the mail labelled `Mail`, the episode labelled `History` and the conversation labelled `Conversation`, and opening the mail SHALL open it in Mail

### Requirement: SRH-017 The Find screen
The app SHALL have one find field, under the bar on the phone and on top of the page on a wide screen; focusing it SHALL open Find. Typing SHALL show the groups as they come; two or more words SHALL also offer `Ask me this as a question` with a yellow Ask. With nothing typed, Find SHALL show a few things to try and the questions asked before (CHT-019). Search, quick jump and chat SHALL have no other entry in the new frontend.

#### Scenario: SRH-017.a From a word to a question
- **GIVEN** the synthetic world and a fake model for `chat.respond`
- **WHEN** a user focuses the find field, types `eneco`, then `energy this year`, and presses Ask
- **THEN** the groups SHALL show for `eneco` with no offer to ask, the offer SHALL show for `energy this year`, and the answer SHALL show in prose with its sources

## REMOVED Requirements

### Requirement: SRH-005 The search page
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Find or ask (SRH-013 to SRH-017).

