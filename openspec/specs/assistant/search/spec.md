# assistant/search Specification

## Purpose

Search across everything (issue #21, ADR 0011): a local index of documents and their file text, todos,
deadlines, facts, rules, subjects, mail, memory episodes and conversations, searched by keyword and by meaning, narrowed by kind, area and subject.
Users search on the search page; the chat assistant searches with the `search.find` read tool, which never
returns a sensitive fact.

## Requirements

### Requirement: SRH-001 What is indexed
The instance SHALL keep a full-text index, inside its encrypted database, of every item that is not deleted: documents (title, type, counterparty, date, amount, file text), todos (title, notes), memory facts (key label, text, value), rules (text) and subjects (name, aliases, kind). A fact whose key has a deadline rule (SBJ-002) SHALL be found as a `deadline` with its state (TSK-001). Nothing about the index or a search SHALL leave the machine.

#### Scenario: SRH-001.a Text in a document's file is found
- **GIVEN** a PDF invoice of `Example Plumbing` filed in `Household` whose text holds `boiler service`, while its title and fields do not
- **WHEN** a user searches for `boiler`
- **THEN** the results SHALL hold that document as a `document`, with its title, scope and date

### Requirement: SRH-002 The index stays current
An item that is added, changed or deleted SHALL show as such in the next search. The index SHALL be derived data: rebuilding it from the items SHALL give the same results, and it SHALL be rebuilt by the job `search-reindex` when it is missing or older than the code's version of it.

#### Scenario: SRH-002.a Changes show in the next search
- **GIVEN** the todo `Renew the parking permit` and the document `Old lease` in `Household`
- **WHEN** the todo is renamed to `Renew the residents permit`, the document is deleted, and a user then searches for `parking`, `residents` and `lease`
- **THEN** `parking` and `lease` SHALL find nothing, and `residents` SHALL find the todo

#### Scenario: SRH-002.b The index can be rebuilt
- **GIVEN** a document, a todo, a fact, a rule and a subject, and the results of searching for each of their titles
- **WHEN** the index is emptied and the job `search-reindex` runs
- **THEN** every search SHALL give the same results as before, and no provider SHALL have been contacted

### Requirement: SRH-003 Matching
A search SHALL find the items that match every word of its text, ignoring case and accents, a word matching any word of the item that starts with it. An amount typed with a dot, a comma or a currency sign SHALL match a document of that amount, and a date typed as `2027-01-20`, `20-01-2027` or `20/01/2027` an item with that date. Results SHALL be ranked, a match in a title, name or alias above one in other text only, at most 50.

#### Scenario: SRH-003.a Case, accents and prefixes
- **GIVEN** the subject `Café de Hoek` and the document `Example Plumbing invoice`
- **WHEN** a user searches for `cafe`, then for `PLUMB`
- **THEN** the first search SHALL find the subject and the second the document

#### Scenario: SRH-003.b Amounts and dates as typed
- **GIVEN** the document `Example Plumbing invoice` of `EUR 123.45` dated `2027-01-20`
- **WHEN** a user searches for `123,45`, for `€ 123.45`, and for `20-01-2027`
- **THEN** each search SHALL find the document

#### Scenario: SRH-003.c Every word must match, titles first
- **GIVEN** the todo `Book the boiler service`, the document `Example Plumbing invoice` whose file text holds `boiler service`, and the todo `Book a table`
- **WHEN** a user searches for `boiler service`
- **THEN** the results SHALL be the todo and then the document, and SHALL NOT hold `Book a table`

### Requirement: SRH-005 The search page
The search page SHALL take a text and the facets as URL parameters, so a search can be linked and works without scripts. It SHALL show each result's plain kind label, title, scope, date where there is one, and a short piece of the matching text with the matched words marked, linking to the item's page (a fact or a rule to its memory or subject page). It SHALL show the facet counts as filters, and SHALL say which areas it searched (P11). It SHALL use the plain words of the glossary (UIX-003).

#### Scenario: SRH-005.a Results on the search page
- **GIVEN** the document `Example Plumbing invoice` in `Household` whose file text holds `boiler service`
- **WHEN** a user opens the search page with the text `boiler`
- **THEN** the page SHALL list the document with its kind label, title, `Household`, its date and a piece of text in which `boiler` is marked, linking to the document's page, and SHALL say it searched all areas

#### Scenario: SRH-005.b Nothing found
- **WHEN** a user searches for `zzzz` on the search page
- **THEN** the page SHALL say nothing was found for `zzzz` and offer to search all kinds and all areas when a facet was set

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

### Requirement: SRH-007 Sensitive facts in search
A sensitive fact (MEM-004, SBJ-004) SHALL never be in the result of `search.find`, nor counted in its facets. The search page SHALL show a sensitive fact, marked as sensitive, to a logged-in user, since sensitive facts are shown in the UI.

#### Scenario: SRH-007.a Sensitive facts stay out of the tool
- **GIVEN** in `Household` the sensitive fact `Alarm code is 4321` and the fact `Alarm serviced in May`
- **WHEN** `search.find` is called for `Household` with `alarm`
- **THEN** the result SHALL hold `Alarm serviced in May`, SHALL NOT contain `4321`, and its count for `fact` SHALL be 1

#### Scenario: SRH-007.b The page shows sensitive facts marked
- **GIVEN** the same facts
- **WHEN** a user searches for `alarm` on the search page
- **THEN** both facts SHALL be listed, and `Alarm code is 4321` SHALL be marked as sensitive

### Requirement: SRH-008 Search by meaning
A search with text SHALL also embed the text through the workload `index.embed` (LLM-018) and find the items whose stored vectors from the same model are closest to it, at most 50, above a similarity floor. It SHALL merge them with the keyword results (SRH-003) into one ranking, an item matching both counting once. When the embedding call waits or fails, the search SHALL give the keyword results only, and the search page SHALL say that searching by meaning is unavailable and why.

#### Scenario: SRH-008.a A document found by meaning
- **GIVEN** the document `Policy for the family vehicle`, and a fake embedding model that puts `car insurance` close to it and far from the todo `Water the plants`
- **WHEN** a user searches for `car insurance`
- **THEN** the results SHALL hold the document, though no word of it starts with `car` or `insurance`, and SHALL NOT hold the todo

#### Scenario: SRH-008.b No embedding model
- **GIVEN** the document `Example Plumbing invoice` and no embedding model connection
- **WHEN** a user searches for `plumbing` on the search page
- **THEN** the page SHALL list the document, say that searching by meaning is unavailable because no model for it is set up, and link to adding one, and no provider SHALL be contacted

### Requirement: SRH-009 Vectors stay current
The job `search-embed` SHALL embed, in batches through `index.embed`, every indexed item without a vector from the model `index.embed` uses now, or whose text changed since. A vector SHALL be made from the title, the other fields and at most 2,000 characters of the item's text. A sensitive fact SHALL never be embedded (MEM-004). Vectors of another model SHALL be kept until replaced and never compared with those of a different model. Items of a call that waits SHALL wait for the next run.

#### Scenario: SRH-009.a Changed items are embedded again
- **GIVEN** the todo `Book the boiler service` with a vector, renamed to `Book the chimney sweep`
- **WHEN** `search-embed` runs
- **THEN** the embedding model SHALL receive `Book the chimney sweep` once, and the todo SHALL have one vector, made from the new title

#### Scenario: SRH-009.b A new model embeds everything again
- **GIVEN** five items with vectors from the embedding model `embed-a`, which a user then switches off (CON-007), and a reachable embedding model `embed-b`
- **WHEN** a user searches by meaning before and after `search-embed` runs
- **THEN** before, the query SHALL be embedded by `embed-b` and no item SHALL be found by meaning; after, all five SHALL have a vector from `embed-b` and be found by meaning again

#### Scenario: SRH-009.c Sensitive facts are never embedded
- **GIVEN** the sensitive fact `Alarm code is 4321` and the fact `Alarm serviced in May`
- **WHEN** `search-embed` runs
- **THEN** the embedding model SHALL receive `Alarm serviced in May` and SHALL NOT receive `4321`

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
- **WHEN** the user searches for `permit` on the search page
- **THEN** the page SHALL list the mail labelled `Mail` linking to its page, the episode labelled `History` linking to the history on the memory page of `Household`, and the conversation labelled `Conversation` linking to it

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

### Requirement: SRH-013 Find, in four groups
The Find API SHALL search (SRH-003, SRH-008) every area the user can see, or the areas in view when given, and return the matches in four groups in this order: people and things (subjects), mail, papers and money (transactions), at most 3 each, with the number of further matches per group. Each match SHALL carry its title, area, one short line and what it links to. Other kinds SHALL NOT be returned here.

#### Scenario: SRH-013.a A word finds in every group
- **GIVEN** the subject `Eneco`, 4 mails, 3 papers and 2 transactions that match `eneco`, in `Household`
- **WHEN** a user finds `eneco` with all areas in view
- **THEN** the answer SHALL hold `Eneco` under people and things, 3 mails with 1 more, 3 papers and 2 transactions, in that group order

#### Scenario: SRH-013.b Every area by default
- **GIVEN** a paper matching `vos` in `Business` and a mail matching `vos` in `Household`
- **WHEN** a user finds `vos` without naming an area
- **THEN** both SHALL be found, each with its area

### Requirement: SRH-014 Find in one place
The Find API SHALL take a place (`mail`, `papers` or `money`) and then return only that group, at most 20 matches. The find field on Mail, Papers and Money SHALL search in that place, and SHALL still offer to ask (CHT-017).

#### Scenario: SRH-014.a Only mail
- **GIVEN** the matches of SRH-013.a
- **WHEN** a user finds `eneco` in `mail`
- **THEN** the answer SHALL hold the 4 mails and nothing else

### Requirement: SRH-015 What I know about a person or thing
A subject found SHALL unfold in place what autodo knows about it: its kind and area, its facts that are not sensitive, and how many mails, papers and payments are linked to it. A sensitive fact SHALL be shown only as marked sensitive with its value hidden until the user asks for it (SRH-007).

#### Scenario: SRH-015.a What I know
- **GIVEN** the subject `Eneco` with the fact `customer number` `55 20 183`, a sensitive fact, 11 linked papers and 14 linked mails
- **WHEN** a user unfolds `Eneco` in Find
- **THEN** it SHALL show the kind, the area, the customer number, the sensitive fact marked with its value hidden, and the counts 11 papers and 14 mails

### Requirement: SRH-016 A match opens in place
A mail, paper or payment found SHALL open in place with its short version (the mail's gist, MTR-020; the paper's facts; the payment's amount and state, LED-018) and a link to open it in Mail, Papers or Money.

#### Scenario: SRH-016.a Opened in place
- **GIVEN** the paper `Eneco, bill for November` found by `eneco`
- **WHEN** a user opens it from Find
- **THEN** its amount, date and folder SHALL be shown in place with a link that opens it in Papers

### Requirement: SRH-017 The Find screen
The new frontend SHALL have one find field, under the bar on the phone and on top of the page on a wide screen; focusing it SHALL open Find. Typing SHALL show the groups as they come; two or more words SHALL also offer `Ask me this as a question` with a yellow Ask. With nothing typed, Find SHALL show a few things to try and the questions asked before (CHT-019). Search, quick jump and chat SHALL have no other entry in the new frontend.

#### Scenario: SRH-017.a From a word to a question
- **GIVEN** the synthetic world and a fake model for `chat.respond`
- **WHEN** a user focuses the find field, types `eneco`, then `energy this year`, and presses Ask
- **THEN** the groups SHALL show for `eneco` with no offer to ask, the offer SHALL show for `energy this year`, and the answer SHALL show in prose with its sources
