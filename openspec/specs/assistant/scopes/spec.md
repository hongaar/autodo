# assistant/scopes Specification

## Purpose

Scopes as data (constitution P11, ADR 0009): a flat list of areas that the users define, one of them the default,
each described by a charter that the assistant reads as context, with its own modules and redaction settings.
Every item belongs to exactly one area, and the `scope.assign` workload places incoming items.

## Requirements

### Requirement: SCP-002 Removing a scope
A user SHALL be able to remove an area that has no items and is not the default area (SCP-011). Removing an area that has items SHALL be refused, naming how many it has. Removing the default area SHALL be refused. A removal SHALL be recorded in the audit log.

#### Scenario: SCP-002.a A scope in use is not removed
- **GIVEN** the area `Example BV` with three memory facts
- **WHEN** a user removes `Example BV`
- **THEN** the removal SHALL be refused naming 3 items, and `Example BV` SHALL remain

#### Scenario: SCP-002.b An empty scope is removed
- **GIVEN** the area `Garden` without items, which is not the default area
- **WHEN** a user removes it
- **THEN** it SHALL no longer be an area, and the audit log SHALL record the removal

#### Scenario: SCP-002.c The default area stays
- **GIVEN** the default area `Household` without items, and the area `Example BV`
- **WHEN** a user removes `Household`
- **THEN** the removal SHALL be refused, and `Household` SHALL remain

### Requirement: SCP-003 Charter
Each area SHALL have a charter of up to 8000 characters. A saved charter SHALL apply to the next effective context built (SCP-015). Every change SHALL be recorded in the audit log, and earlier versions of the charter SHALL be kept with who saved them and when.

#### Scenario: SCP-003.a Editing the charter
- **GIVEN** the scope `Example BV` with an empty charter
- **WHEN** `alex` saves the charter `Dutch BV, quarterly BTW, trades as Example Trading`
- **THEN** the next effective context for `Example BV` SHALL contain that text, and the audit log SHALL record the change with actor `user:alex`

#### Scenario: SCP-003.b Earlier versions are kept
- **GIVEN** a charter saved twice, first by `alex` and then by `sam`
- **WHEN** a user opens the scope's page
- **THEN** it SHALL list both versions, newest first, each with its author and UTC time

### Requirement: SCP-006 Every item belongs to exactly one scope
Every item SHALL be stored with exactly one scope; an item without a scope, or with a scope that does not exist, SHALL be refused. Memory facts and rules are items. Moving an item to another scope SHALL be recorded in the audit log, and when the item was placed by the assistant, it SHALL also be recorded as an episode with the outcome `corrected` (MEM-003).

#### Scenario: SCP-006.a An item without a scope is refused
- **WHEN** a module stores an item without a scope, or with the id of a removed scope
- **THEN** the store SHALL refuse it and nothing SHALL be written

#### Scenario: SCP-006.b Correcting an assistant's placement
- **GIVEN** an item that `scope.assign` placed in `Household`
- **WHEN** `alex` moves it to `Example BV`
- **THEN** it SHALL belong to `Example BV` only, the audit log SHALL record the move, and `Example BV` SHALL get an episode with the outcome `corrected` that names both scopes

### Requirement: SCP-007 The scope.assign workload
The `scope.assign` workload (sent to the chosen model, LLM-020; its threshold is `ai.threshold`, LLM-015) SHALL choose an incoming item's scope. The item SHALL first be stored in the caller's default scope. The request SHALL list every scope by id with its effective context. An answer naming an existing scope at or above the threshold SHALL move the item there. Otherwise, or when the call waits, the item SHALL stay and be marked `needs review` with the reason.

#### Scenario: SCP-007.a The workload is declared
- **WHEN** the workloads are listed
- **THEN** they SHALL include `scope.assign`

#### Scenario: SCP-007.b A confident answer moves the item
- **GIVEN** the scopes `Household` and `Example BV`, and a fake model that answers the id of `Example BV` with confidence `0.9`
- **WHEN** an item with default scope `Household` is assigned
- **THEN** the item SHALL belong to `Example BV`, and the request SHALL have carried both scopes by id with their effective contexts

#### Scenario: SCP-007.c Otherwise the item stays and needs review
- **GIVEN** a model that answers an id that does not exist, or the id of `Example BV` with confidence `0.4`, or no reachable model
- **WHEN** an item with default scope `Household` is assigned
- **THEN** the item SHALL belong to `Household` and be marked `needs review`, with the reason `unknown scope`, `low confidence` or the waiting reason

### Requirement: SCP-009 scope.assign sees each scope's subjects
In a `scope.assign` request (SCP-007), each scope's context SHALL be followed by the name, kind and aliases of each subject the scope administers that is not merged (SBJ-001). When a scope's context and subjects do not fit the scope's share of the context size (SCP-017), the subjects SHALL take at most half of it; aliases SHALL be left out first, then subjects, the most recently created first.

#### Scenario: SCP-009.a Only a subject identifies the scope
- **GIVEN** the scopes `Household` and `Example BV` with charters that do not mention it, the subject `Example Street 1` of kind `property` in `Example BV`, and the subject `the rental` merged into it, no reachable local model and a reachable cloud model
- **WHEN** the item `Tenant letter about the rental at Example Street 1` with default scope `Household` is assigned
- **THEN** the context of `Example BV` in the request SHALL list `Example Street 1` with kind `property` and the alias `the rental`, and SHALL NOT list `the rental` as a subject of its own, and the cloud model SHALL receive the same placeholders in the item and in that context, and SHALL NOT receive `Example Street 1` or `the rental`

#### Scenario: SCP-009.b Over budget, aliases and then the newest subjects go first
- **GIVEN** a scope whose share of the context size fits its charter and two of its three subjects without their aliases
- **WHEN** an item is assigned
- **THEN** its context SHALL contain the charter and the two oldest subjects without aliases, and SHALL leave out the newest subject

### Requirement: SCP-010 An area has a paper stock
Every area SHALL have a paper stock: `mint`, `sky`, `butter` or `lilac`. A new area SHALL
get the first stock in that order that no other area uses, and `mint` again when all are used. The user SHALL
be able to change it. `pink` SHALL belong to All areas and SHALL not be given to an area. No behaviour SHALL
depend on the stock beyond how the area is drawn.

#### Scenario: SCP-010.a Stocks in order
- **GIVEN** an instance whose only area is `Household`
- **WHEN** the user adds the area `Business`
- **THEN** `Household` SHALL have the stock `mint` and `Business` the stock `sky`

#### Scenario: SCP-010.b Changing a stock
- **WHEN** the user gives `Business` the stock `butter`
- **THEN** the stock SHALL be stored with the area, and a stock of `pink` SHALL be refused

### Requirement: SCP-011 One area to start with, and a default area
Setting up a fresh instance SHALL create one area named `Household` in the language chosen at setup (`Huishouden` in Dutch), attributed to the user who set it up. An instance SHALL always have exactly one default area, `Household` at first. Whatever is made without an area given SHALL go to the default area. A user SHALL be able to rename the default area and to make another area the default; every change SHALL be audited. No behaviour SHALL depend on the default area's name (P11).

#### Scenario: SCP-011.a A fresh instance has Household
- **WHEN** `alex` sets up a fresh instance in English
- **THEN** the instance SHALL have exactly one area, `Household`, marked as the default, and the audit log SHALL record its creation with actor `user:alex`

#### Scenario: SCP-011.b Renaming the default area
- **GIVEN** a fresh instance with the default area `Household`
- **WHEN** `alex` renames it to `Home`
- **THEN** `Home` SHALL be the default area, and no other area SHALL exist

#### Scenario: SCP-011.c Things without an area go to the default area
- **GIVEN** the areas `Household`, the default, and `Example BV`, and no area chosen before
- **WHEN** a user opens a new chat with no area in view and sends a message
- **THEN** the conversation SHALL belong to `Household`

#### Scenario: SCP-011.d Another default
- **GIVEN** the areas `Household`, the default, and `Example BV`
- **WHEN** `alex` makes `Example BV` the default area
- **THEN** `Example BV` SHALL be the default, `Household` SHALL NOT be, and the audit log SHALL record the change

### Requirement: SCP-013 Areas are a flat list
Areas (scopes) SHALL be created and renamed by a user. An area SHALL have a name and SHALL NOT have a parent or children. Names SHALL be non-empty, at most 80 characters and unique on the instance, ignoring case. Every change SHALL be recorded in the audit log (USR-006). No behaviour SHALL depend on an area's name (constitution P11).

#### Scenario: SCP-013.a Creating areas
- **GIVEN** the default area `Household`
- **WHEN** `alex` creates the area `Example BV`, then the area `Garden`
- **THEN** the areas SHALL be `Household`, `Example BV` and `Garden`, none inside another, and the audit log SHALL show both creations with actor `user:alex`

#### Scenario: SCP-013.b Invalid names are refused
- **GIVEN** the area `Household`
- **WHEN** a user creates an area named `household`, or an area with an empty name
- **THEN** it SHALL be refused and no area SHALL be created

#### Scenario: SCP-013.c Names carry no behaviour
- **GIVEN** two areas with the same charter and the same memory, named `Business` and `Area 2`
- **WHEN** the effective context of each is built for the same workload
- **THEN** the two contexts SHALL be equal apart from the area names and ids

### Requirement: SCP-014 Modules per area
Modules SHALL declare themselves to the instance with a name and a description. Each area SHALL have its own list of enabled modules; a new area SHALL have none enabled. A user SHALL be able to change an area's list, audited.

#### Scenario: SCP-014.a Each area keeps its own list
- **GIVEN** the installed modules `alpha` and `beta`, the area `Household` with `alpha` enabled, and the new area `Garden`
- **WHEN** the modules of `Garden` are read, and then only `beta` is enabled there
- **THEN** `Garden` SHALL first have no module enabled and then only `beta`, `Household` SHALL still have only `alpha`, and the audit log SHALL record the change

#### Scenario: SCP-014.b No modules installed
- **WHEN** no module is installed and an area's modules are listed
- **THEN** the list SHALL be empty, and enabling a module SHALL be refused

### Requirement: SCP-015 Effective context of an area
An area's effective context SHALL hold its name, charter, rules and non-sensitive facts (MEM-004), and nothing of any other area. It SHALL fit the workload's context size, at one token per 4 characters. The charter SHALL always be included. Other items SHALL be left out as needed, the lowest-confidence and then oldest facts first. The build SHALL report what was left out.

#### Scenario: SCP-015.a Only the area's own context
- **GIVEN** the area `Household` with the charter `Family of four` and the fact `Bin day is Tuesday`, and the area `Garden` with the charter `Allotment garden`
- **WHEN** the effective context of `Garden` is built
- **THEN** it SHALL contain `Allotment garden`, and SHALL NOT contain `Family of four` or `Bin day is Tuesday`

#### Scenario: SCP-015.b Over budget, the weakest facts go first
- **GIVEN** the area `Household` with a charter and four facts, two with confidence `0.5` and two with `0.9`, and a context size that fits the charter and two facts
- **WHEN** the effective context of `Household` is built
- **THEN** it SHALL contain the charter and the two facts with confidence `0.9`, and SHALL leave out the two with `0.5`

#### Scenario: SCP-015.c Preview with what was left out
- **GIVEN** the area from SCP-015.b
- **WHEN** the effective context of `Household` is built for `scope.assign`
- **THEN** it SHALL report the two facts that were left out

### Requirement: SCP-016 What goes along with a move
When a user moves a mail or a document to another scope (SCP-006), the open todos that follow up only that item SHALL move with it, and for a mail, so SHALL the documents filed from its attachments (MTR-011). Undoing the move SHALL move them all back.

#### Scenario: SCP-016.a Its todo and papers go along
- **GIVEN** a mail in `Household` with one attachment filed as a document, an open todo that follows up only the mail, a done todo that follows it up, and an open todo that follows up the mail and another mail
- **WHEN** `alex` moves the mail to `Example BV`
- **THEN** the mail, the document and the first todo SHALL belong to `Example BV`, and the done todo and the todo that also follows up the other mail SHALL stay in `Household`

#### Scenario: SCP-016.b Undo brings it all back
- **GIVEN** the move of SCP-016.a
- **WHEN** `alex` undoes it
- **THEN** the mail, the document and the todo SHALL belong to `Household` again

### Requirement: SCP-018 A summary stands in when memory doesn't fit
When an area's effective context (SCP-015) does not fit with every item and the area has a current summary (MEM-015), the summary SHALL stand in for the items it was made from, placed after the charter, and the other items SHALL follow as they are. A summary SHALL be current when none of its items has since been changed, moved or deleted. When everything fits, the summary SHALL NOT be used. The summary SHALL be left out only after every item.

#### Scenario: SCP-018.a Over budget, the summary stands in
- **GIVEN** the area `Household` with a current summary made from its 40 facts, the fact `Bin day is Tuesday` added after it, and a context size that fits the charter, the summary and one fact but not all 41 facts
- **WHEN** the effective context of `Household` is built
- **THEN** it SHALL contain the charter, the summary and `Bin day is Tuesday`, and none of the 40 facts

#### Scenario: SCP-018.b Everything fits, no summary
- **GIVEN** the area `Household` with a current summary, and a context size that fits the charter and all its facts
- **WHEN** the effective context of `Household` is built
- **THEN** it SHALL contain every fact and SHALL NOT contain the summary

#### Scenario: SCP-018.c A forgotten fact stops the summary
- **GIVEN** the area from SCP-018.a, after a user deletes one of the 40 facts
- **WHEN** the effective context of `Household` is built
- **THEN** it SHALL NOT contain the summary, and SHALL be built from the facts as in SCP-015.b

### Requirement: SCP-017 scope.assign shares its context size
A `scope.assign` request (SCP-007) SHALL share its context size over the areas by need. An area whose context
and subjects (SCP-009) need less than its share SHALL get what it needs. What is left SHALL be shared over the
areas that need more, where the default area (SCP-011) counts as two areas and every other area as one.

#### Scenario: SCP-017.a A small area leaves room for a large one
- **GIVEN** the areas `Household`, the default, with a charter and many facts, and `Garden` with only a short charter, together needing more than the context size
- **WHEN** an item is assigned
- **THEN** the context of `Garden` SHALL hold its whole charter, and the context of `Household` SHALL use the rest of the context size, more than half of it

#### Scenario: SCP-017.b The default area counts twice
- **GIVEN** the areas `Household`, the default, `Example BV` and `Garden`, each with more facts than fit a third of the context size
- **WHEN** an item is assigned
- **THEN** the context of `Household` SHALL be about twice the size of that of `Example BV`, and `Example BV` and `Garden` SHALL be about the same size
