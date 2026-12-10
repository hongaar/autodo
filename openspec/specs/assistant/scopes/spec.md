# assistant/scopes Specification

## Purpose

Scopes as data (constitution P11, ADR 0009): a flat list of areas that the users define, one of them the default,
each described by a charter that the assistant reads as context, with its own modules and redaction settings.
Every item belongs to exactly one area, and the `scope.assign` workload places incoming items.

## Requirements

### Requirement: SCP-001 Scopes are a user-defined tree
A user SHALL be able to create, rename and move scopes on a scopes page. A scope SHALL have a name and an optional parent. Names SHALL be non-empty, at most 80 characters and unique on the instance, ignoring case. Moving a scope under itself or one of its descendants SHALL be refused. Every change SHALL be recorded in the audit log (USR-006). No behaviour SHALL depend on a scope's name (constitution P11).

#### Scenario: SCP-001.a Creating a tree
- **WHEN** `alex` creates the scope `Household`, then the scope `Garden` with parent `Household`
- **THEN** the scopes page SHALL show `Garden` under `Household`, and the audit log SHALL show both creations with actor `user:alex`

#### Scenario: SCP-001.b Cycles are refused
- **GIVEN** the scopes `Household` and `Garden`, with `Garden` under `Household`
- **WHEN** a user moves `Household` under `Garden`
- **THEN** the page SHALL say that a scope cannot move under its own descendant, and the tree SHALL NOT change

#### Scenario: SCP-001.c Invalid names are refused
- **GIVEN** the scope `Household`
- **WHEN** a user creates a scope named `household`, or a scope with an empty name
- **THEN** the page SHALL name the problem and no scope SHALL be created

#### Scenario: SCP-001.d Names carry no behaviour
- **GIVEN** two scopes with the same charter and the same memory, named `Business` and `Scope 2`
- **WHEN** the effective context of each is built for the same workload
- **THEN** the two contexts SHALL be equal apart from the scope names and ids

### Requirement: SCP-002 Removing a scope
A user SHALL be able to remove a scope that has no child scopes and no items. Removing a scope that has either SHALL be refused, naming how many child scopes and items it has. A removal SHALL be recorded in the audit log.

#### Scenario: SCP-002.a A scope in use is not removed
- **GIVEN** the scope `Household` with one child scope and three memory facts
- **WHEN** a user removes `Household`
- **THEN** the page SHALL say it has 1 area inside it and 3 items (UIX-020), and `Household` SHALL remain

#### Scenario: SCP-002.b An empty scope is removed
- **GIVEN** the scope `Garden` without children or items
- **WHEN** a user removes it
- **THEN** it SHALL no longer be listed, and the audit log SHALL record the removal

### Requirement: SCP-003 Charter
Each scope's page SHALL let a user edit its charter, up to 8000 characters. A saved charter SHALL apply to the next effective context built (SCP-005). Every change SHALL be recorded in the audit log, and the scope's page SHALL list earlier versions of the charter with who saved them and when.

#### Scenario: SCP-003.a Editing the charter
- **GIVEN** the scope `Example BV` with an empty charter
- **WHEN** `alex` saves the charter `Dutch BV, quarterly BTW, trades as Example Trading`
- **THEN** the next effective context for `Example BV` SHALL contain that text, and the audit log SHALL record the change with actor `user:alex`

#### Scenario: SCP-003.b Earlier versions are kept
- **GIVEN** a charter saved twice, first by `alex` and then by `sam`
- **WHEN** a user opens the scope's page
- **THEN** it SHALL list both versions, newest first, each with its author and UTC time

### Requirement: SCP-004 Enabled modules are inherited
Modules SHALL declare themselves to the instance with a name and a description. A scope SHALL either inherit the enabled modules of its parent or set its own list; a scope without a parent that sets nothing SHALL have no modules enabled. A scope's page SHALL show its effective list and where each entry comes from. When no module is installed, the page SHALL say so.

#### Scenario: SCP-004.a A child inherits its parent's modules
- **GIVEN** the installed modules `alpha` and `beta`, and the scope `Household` with `alpha` enabled
- **WHEN** a user opens the page of its child `Garden`, which sets nothing
- **THEN** the page SHALL show `alpha` as enabled, inherited from `Household`

#### Scenario: SCP-004.b A child overrides
- **GIVEN** the same scopes
- **WHEN** a user sets `Garden` to enable only `beta`
- **THEN** `Garden` SHALL have only `beta` enabled, `Household` SHALL still have only `alpha`, and the audit log SHALL record the change

#### Scenario: SCP-004.c No modules installed
- **WHEN** no module is installed and a user opens a scope's page
- **THEN** the page SHALL say that no modules are installed yet

### Requirement: SCP-005 Effective context
A scope's effective context SHALL list each scope from the root of its branch down to the scope itself, each with its name, charter, rules and non-sensitive facts (MEM-004). It SHALL fit the workload's context size, at one token per 4 characters. Charters and pinned items SHALL always be included. Other items SHALL be left out as needed, the most distant ancestor's first, and within a scope the lowest-confidence and then oldest facts first. A preview SHALL show what was left out.

#### Scenario: SCP-005.a Ancestors come first
- **GIVEN** the scope `Household` with the charter `Family of four` and the fact `Bin day is Tuesday`, and its child `Garden` with the charter `Allotment garden`
- **WHEN** the effective context of `Garden` is built
- **THEN** it SHALL list `Household` with its charter and fact, followed by `Garden` with its charter

#### Scenario: SCP-005.b Over budget, distant ancestors' items go first
- **GIVEN** a context size that fits the charters, one pinned fact of `Household`, and only two of the four unpinned facts of `Household` and `Garden`
- **WHEN** the effective context of `Garden` is built
- **THEN** it SHALL contain both charters, the pinned fact and the two unpinned facts of `Garden`, and SHALL leave out the two unpinned facts of `Household`

#### Scenario: SCP-005.c Preview with what was left out
- **GIVEN** the scopes from SCP-005.b
- **WHEN** a user opens the effective context preview of `Garden` for `scope.assign`
- **THEN** the page SHALL show the context and list the two facts that were left out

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
