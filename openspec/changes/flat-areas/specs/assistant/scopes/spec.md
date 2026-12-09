## ADDED Requirements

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

### Requirement: SCP-012 Upgrading makes nested areas flat
On upgrade, every scope SHALL become an area without a parent, keeping its id, name and items. A former child SHALL keep every setting it inherited (modules, autonomy, tuning, redaction) as its own, and SHALL get a new charter version that ends with its ancestors' charters, nearest first, each under `From <name>:`. The oldest former top-level scope, else a new `Household`, SHALL become the default area. Each change SHALL be audited with actor `system`.

#### Scenario: SCP-012.a Nothing is lost or changes behaviour
- **GIVEN** a synthetic database with `Household`, its child `Garden` and grandchild `Shed`, and `Example BV` with its child `Projects`; `Household` with the charter `Family of four`, the module `alpha`, `example.tag` at `suggest` and `urgent` of `example.sort` at `Strict`; `Garden` with `example.tag` at `off`; and one fact in each scope
- **WHEN** the instance is upgraded
- **THEN** all five SHALL be areas without a parent; each fact SHALL be in the same area; `Shed` SHALL have `alpha`, `example.tag` at `off` and `urgent` at `Strict`, each `set here`; and the effective context of `Shed` SHALL hold `From Household:` followed by `Family of four`

#### Scenario: SCP-012.b The default after upgrade
- **GIVEN** a database whose oldest top-level scope is `Household`
- **WHEN** the instance is upgraded
- **THEN** `Household` SHALL be the default area

#### Scenario: SCP-012.c An instance without areas
- **GIVEN** a database of an instance set up before this change, with no scopes
- **WHEN** the instance is upgraded
- **THEN** it SHALL have one area, `Household`, marked as the default, and the audit log SHALL record its creation with actor `system`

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

## MODIFIED Requirements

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

## REMOVED Requirements

### Requirement: SCP-001 Scopes are a user-defined tree
**Reason**: areas are a flat list (change `flat-areas`); its inherited behaviour has no place.
**Migration**: replaced by SCP-013; the upgrade (SCP-012) stores every inherited value as the area's own.

### Requirement: SCP-004 Enabled modules are inherited
**Reason**: areas are a flat list (change `flat-areas`); its inherited behaviour has no place.
**Migration**: replaced by SCP-014; the upgrade (SCP-012) stores every inherited value as the area's own.

### Requirement: SCP-005 Effective context
**Reason**: areas are a flat list (change `flat-areas`); its inherited behaviour has no place.
**Migration**: replaced by SCP-015; the upgrade (SCP-012) stores every inherited value as the area's own.
