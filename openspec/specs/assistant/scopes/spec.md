# assistant/scopes Specification

## Purpose

Scopes as data (constitution P11, ADR 0009): a flat list of areas that the users define, one of them the default,
each described by a charter that the assistant reads as context, with its own modules and redaction settings.
Every item belongs to exactly one area, and the `scope.assign` workload places incoming items.

## Requirements

### Requirement: SCP-002 Removing a scope
A user SHALL be able to remove an area that has no items and is not the default area (SCP-011). Removing an area that has items SHALL be refused, naming how many it has. Removing the default area SHALL be refused, saying to make another area the default first. A removal SHALL be recorded in the audit log.

#### Scenario: SCP-002.a A scope in use is not removed
- **GIVEN** the area `Example BV` with three memory facts
- **WHEN** a user removes `Example BV`
- **THEN** the page SHALL say it has 3 items (UIX-020), and `Example BV` SHALL remain

#### Scenario: SCP-002.b An empty scope is removed
- **GIVEN** the area `Garden` without items, which is not the default area
- **WHEN** a user removes it
- **THEN** it SHALL no longer be listed, and the audit log SHALL record the removal

#### Scenario: SCP-002.c The default area stays
- **GIVEN** the default area `Household` without items, and the area `Example BV`
- **WHEN** a user removes `Household`
- **THEN** the page SHALL say to make another area the default first, and `Household` SHALL remain

### Requirement: SCP-003 Charter
Each scope's page SHALL let a user edit its charter, up to 8000 characters. A saved charter SHALL apply to the next effective context built (SCP-015). Every change SHALL be recorded in the audit log, and the scope's page SHALL list earlier versions of the charter with who saved them and when.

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
The `scope.assign` workload (profile `identifiers_and_entities`; its policy and threshold come from the defaults, LLM-016) SHALL choose an incoming item's scope. The item SHALL first be stored in the caller's default scope. The request SHALL list every scope by id with its effective context. An answer naming an existing scope at or above the threshold SHALL move the item there. Otherwise, or when the call waits, the item SHALL stay and be marked `needs review` with the reason.

#### Scenario: SCP-007.a The workload is declared
- **WHEN** a user opens the workloads page
- **THEN** it SHALL list `scope.assign` with the mode of the defaults

#### Scenario: SCP-007.b A confident answer moves the item
- **GIVEN** the scopes `Household` and `Example BV`, and a fake model that answers the id of `Example BV` with confidence `0.9`
- **WHEN** an item with default scope `Household` is assigned
- **THEN** the item SHALL belong to `Example BV`, and the request SHALL have carried both scopes by id with their effective contexts

#### Scenario: SCP-007.c Otherwise the item stays and needs review
- **GIVEN** a model that answers an id that does not exist, or the id of `Example BV` with confidence `0.4`, or no reachable model
- **WHEN** an item with default scope `Household` is assigned
- **THEN** the item SHALL belong to `Household` and be marked `needs review`, with the reason `unknown scope`, `low confidence` or the waiting reason

### Requirement: SCP-008 Onboarding interview
Creating a scope SHALL offer a short interview: its purpose, its legal or household form, the people involved and important counterparties. The `scope.draft_charter` workload (default `local_first`, threshold `0.6`, `without_local_redaction: wait`, profile `identifiers_and_entities`) SHALL draft a charter from the answers into the editor, which SHALL be saved only when the user saves it. A waiting call SHALL keep the answers and say why. The interview MAY be skipped.

#### Scenario: SCP-008.a The interview drafts a charter
- **GIVEN** a new scope `Example BV` and a fake model that answers a draft charter
- **WHEN** a user answers the interview questions and asks for a draft
- **THEN** the charter editor SHALL show the draft, and the scope's charter SHALL stay empty until the user saves it

#### Scenario: SCP-008.b A waiting draft keeps the answers
- **GIVEN** no reachable model that the policy allows
- **WHEN** a user asks for a draft
- **THEN** the page SHALL show the waiting reason and the answers as entered, and the charter SHALL NOT change

### Requirement: SCP-009 scope.assign sees each scope's subjects
In a `scope.assign` request (SCP-007), each scope's context SHALL be followed by the name, kind and aliases of each subject the scope administers that is not merged (SBJ-001). The subjects SHALL take at most half of the scope's share of the context size; aliases SHALL be left out first, then subjects, the most recently created first.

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
A user SHALL be able to create and rename areas (scopes) on the areas page. An area SHALL have a name and SHALL NOT have a parent or children. Names SHALL be non-empty, at most 80 characters and unique on the instance, ignoring case. Every change SHALL be recorded in the audit log (USR-006). No behaviour SHALL depend on an area's name (constitution P11).

#### Scenario: SCP-013.a Creating areas
- **GIVEN** the default area `Household`
- **WHEN** `alex` creates the area `Example BV`, then the area `Garden`
- **THEN** the areas page SHALL list `Household`, `Example BV` and `Garden`, none inside another, and the audit log SHALL show both creations with actor `user:alex`

#### Scenario: SCP-013.b Invalid names are refused
- **GIVEN** the area `Household`
- **WHEN** a user creates an area named `household`, or an area with an empty name
- **THEN** the page SHALL name the problem and no area SHALL be created

#### Scenario: SCP-013.c Names carry no behaviour
- **GIVEN** two areas with the same charter and the same memory, named `Business` and `Area 2`
- **WHEN** the effective context of each is built for the same workload
- **THEN** the two contexts SHALL be equal apart from the area names and ids

### Requirement: SCP-014 Modules per area
Modules SHALL declare themselves to the instance with a name and a description. Each area SHALL have its own list of enabled modules; a new area SHALL have none enabled. An area's page SHALL show the list and let a user change it, audited. When no module is installed, the page SHALL say so.

#### Scenario: SCP-014.a Each area keeps its own list
- **GIVEN** the installed modules `alpha` and `beta`, the area `Household` with `alpha` enabled, and the new area `Garden`
- **WHEN** a user opens the page of `Garden`, then enables only `beta` there
- **THEN** `Garden` SHALL first have no module enabled and then only `beta`, `Household` SHALL still have only `alpha`, and the audit log SHALL record the change

#### Scenario: SCP-014.b No modules installed
- **WHEN** no module is installed and a user opens an area's page
- **THEN** the page SHALL say that no modules are installed yet

### Requirement: SCP-015 Effective context of an area
An area's effective context SHALL hold its name, charter, rules and non-sensitive facts (MEM-004), and nothing of any other area. It SHALL fit the workload's context size, at one token per 4 characters. The charter and pinned items SHALL always be included. Other items SHALL be left out as needed, the lowest-confidence and then oldest facts first. A preview SHALL show what was left out.

#### Scenario: SCP-015.a Only the area's own context
- **GIVEN** the area `Household` with the charter `Family of four` and the fact `Bin day is Tuesday`, and the area `Garden` with the charter `Allotment garden`
- **WHEN** the effective context of `Garden` is built
- **THEN** it SHALL contain `Allotment garden`, and SHALL NOT contain `Family of four` or `Bin day is Tuesday`

#### Scenario: SCP-015.b Over budget, the weakest facts go first
- **GIVEN** the area `Household` with a charter, one pinned fact and four unpinned facts, two with confidence `0.5` and two with `0.9`, and a context size that fits the charter, the pinned fact and two unpinned facts
- **WHEN** the effective context of `Household` is built
- **THEN** it SHALL contain the charter, the pinned fact and the two facts with confidence `0.9`, and SHALL leave out the two with `0.5`

#### Scenario: SCP-015.c Preview with what was left out
- **GIVEN** the area from SCP-015.b
- **WHEN** a user opens the effective context preview of `Household` for `scope.assign`
- **THEN** the page SHALL show the context and list the two facts that were left out
