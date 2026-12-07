# assistant/subjects Specification

## Purpose

What items are about (ADR 0011): people, houses, cars, pets and other things as thin anchor items with a kind
that is data, one owning scope, facts held in memory, well-known keys that modules register, and links. Sensitive
facts never reach a model, and known subjects feed redaction.

## Requirements

### Requirement: SBJ-001 Subjects
A subject SHALL be an item of kind `subject` with a display name of 1 to 200 characters, a subject kind, and exactly one scope, the one that administers it. Subject kinds SHALL be data: a name of 1 to 40 characters, unique ignoring case, created by a user or by the assistant. No behaviour SHALL depend on a subject kind's name, apart from the redaction label it gives (SBJ-009).

#### Scenario: SBJ-001.a A user creates a subject
- **WHEN** `alex` creates the subject `Jan Jansen` of the new kind `person` in `Household`
- **THEN** the subjects page SHALL list `Jan Jansen` with kind `person` and scope `Household`, the kind `person` SHALL exist, and the action log SHALL record a `subject.create` action by `user:alex`

#### Scenario: SBJ-001.b Kind names carry no behaviour
- **GIVEN** two subjects with the same name, scope, facts and links, one of kind `car` and one of kind `kind 2`
- **WHEN** the context of an item about each is built for the same workload, and their deadlines are listed
- **THEN** the two contexts SHALL be equal apart from the kind names and ids, and so SHALL the deadlines

### Requirement: SBJ-002 Well-known keys
Modules SHALL register well-known fact keys: a lowercase dotted name, an optional label of 1 to 60 characters for people to read, a value type (`date`, `text`, `money` or `identifier`), a default sensitivity, whether it identifies a subject, whether its values are redacted, and an optional deadline rule with a lead time in days. Duplicate keys SHALL be refused at start. A keyed fact's value SHALL parse as its type. `identifier` keys SHALL always be sensitive. A keys page SHALL list every key.

#### Scenario: SBJ-002.a Keys are listed
- **GIVEN** a test module that registers `example.expiry` with the label `Example expires` as a `date` with a deadline rule of 30 days, and `example.plate` as an identifying, redacted `text`
- **WHEN** a user opens the keys page
- **THEN** both SHALL be listed with their attributes, the label of `example.expiry`, and the module's name

#### Scenario: SBJ-002.b Values must parse
- **WHEN** a fact with key `example.expiry` and value `next spring` is stored
- **THEN** it SHALL be refused as `not a date`, and nothing SHALL be written

#### Scenario: SBJ-002.c Identifiers are always sensitive
- **WHEN** a module registers an `identifier` key with a default sensitivity of `not sensitive`, or a user clears the sensitive flag of a fact with an `identifier` key
- **THEN** the registration SHALL be refused at start, and the user's change SHALL be refused as `identifier`

### Requirement: SBJ-003 Facts about a subject
Facts anchored to a subject (MEM-001) SHALL belong to the subject's scope and show on the subject's page and on the memory page. A subject SHALL have at most one current fact per well-known key: storing a new value for the key SHALL replace the current fact, and the replaced one SHALL stay visible in the fact's history. Facts without a key SHALL be kept side by side.

#### Scenario: SBJ-003.a A new value replaces the current one
- **GIVEN** the subject `XX-99-ZZ` with the fact `example.expiry` `2027-03-01`
- **WHEN** the fact `example.expiry` `2028-03-01` is stored for it
- **THEN** the subject's page SHALL show `2028-03-01` as current, and the history SHALL show `2027-03-01` replaced

### Requirement: SBJ-004 Sensitive subject facts never enter a prompt
A sensitive fact about a subject SHALL never be put into any model request, for any workload or policy, through context, a tool result or chat. It SHALL be shown in the UI and MAY be used by deterministic matchers.

#### Scenario: SBJ-004.a Sensitive facts are left out
- **GIVEN** the subject `Jan Jansen` with a sensitive fact holding a passport number generated for the test, and the fact `Prefers mail in Dutch`
- **WHEN** a workload is called for an item about `Jan Jansen`, and the chat reads the subject with a read tool
- **THEN** no request SHALL contain the passport number, and the requests SHALL contain `Prefers mail in Dutch`

### Requirement: SBJ-005 Deterministic resolution
When a subject is created with a fact whose key identifies subjects, and a subject that is not merged already has a current fact with that key and the same value, ignoring case, spaces and dashes, the existing subject SHALL be returned and no new one created. A new subject whose name equals an existing subject's name of the same kind, ignoring case, SHALL be created and flagged as a possible duplicate of it, which the briefing shows (BRF-005).

#### Scenario: SBJ-005.a An identifying fact resolves
- **GIVEN** the subject `Family car` with `example.plate` `XX-99-ZZ`
- **WHEN** the assistant creates the subject `Car` with `example.plate` `xx 99 zz`
- **THEN** `Family car` SHALL be returned, and no new subject SHALL exist

#### Scenario: SBJ-005.b A name match is only flagged
- **GIVEN** the subject `Jan Jansen` of kind `person`
- **WHEN** the assistant creates `jan jansen` of kind `person` without identifying facts
- **THEN** a second subject SHALL exist, flagged as a possible duplicate of `Jan Jansen`

### Requirement: SBJ-006 Create, merge and move
`subject.create`, `subject.merge` and `subject.move_scope` SHALL be `internal` acting tools with default level `act`, logged and undoable (ACT-005). A merge SHALL move one subject's links and facts onto another, keep its name as an alias there, and leave it as a redirect for its page and for new links and facts. Undoing a merge SHALL restore both. A move SHALL change the scope of the subject and its facts, not of the items linking to it.

#### Scenario: SBJ-006.a Merging
- **GIVEN** the subjects `J. Jansen` with one fact and one link, and `Jan Jansen` with one fact
- **WHEN** `J. Jansen` is merged into `Jan Jansen`
- **THEN** `Jan Jansen` SHALL have both facts, the link and the alias `J. Jansen`, and the page of `J. Jansen` SHALL lead to `Jan Jansen`

#### Scenario: SBJ-006.b Undoing a merge
- **GIVEN** the merge from SBJ-006.a
- **WHEN** a user undoes it
- **THEN** each subject SHALL have its own fact again, `J. Jansen` its link, and `Jan Jansen` SHALL no longer have the alias

#### Scenario: SBJ-006.c Moving a subject
- **GIVEN** the subject `Family car` in `Household` with one fact, and a document in `Household` about it
- **WHEN** it is moved to `Example BV`
- **THEN** the subject and its fact SHALL belong to `Example BV`, the document SHALL stay in `Household`, and the action SHALL be logged and undoable

### Requirement: SBJ-007 Subject and subjects pages
A subjects page SHALL list subjects by kind and scope, with who created them and when, and SHALL mark those the assistant created in the last 7 days and possible duplicates. A subject's page SHALL show its name, aliases, kind and scope, its facts with sensitivity and history, its links in both directions (LNK-004), and offer merge and move.

#### Scenario: SBJ-007.a A subject's page
- **GIVEN** the subject `Family car` of kind `car` in `Household`, owned by `Jan Jansen` through an `owns` link, with the fact `example.expiry` `2027-03-01` and one document about it
- **WHEN** a user opens its page
- **THEN** it SHALL show the kind, scope, fact, the incoming `owns` link from `Jan Jansen` and the document under `about`

### Requirement: SBJ-008 Context of an item includes its subjects
When a workload is called for an item, the context SHALL be the effective context of the item's scope (SCP-005), followed by, for each subject the item is about, its name, kind and non-sensitive facts, and the names and kinds of the subjects one link away with the link type. It SHALL fit the workload's context size: the names one link away SHALL be left out first, then subject facts, the lowest-confidence and then oldest first. Charters and pinned items SHALL always stay.

#### Scenario: SBJ-008.a Subjects in context
- **GIVEN** a document in `Household` about `Family car`, which `Jan Jansen` `owns`, and `Family car` with the fact `example.expiry` `2027-03-01`
- **WHEN** the context of the document is built
- **THEN** it SHALL contain the effective context of `Household`, then `Family car` with kind `car` and its fact, and `Jan Jansen` (`person`, `owns`)

#### Scenario: SBJ-008.b Over budget
- **GIVEN** the same items and a context size that fits the scope context and the fact only
- **WHEN** the context of the document is built
- **THEN** it SHALL contain the fact and leave out `Jan Jansen`

### Requirement: SBJ-009 Known subjects feed redaction
Every gateway call SHALL carry as known values (RED-005): the name and aliases of every subject that is not merged, and the values of its current facts whose key identifies subjects or is redacted. Each SHALL be labelled with the subject's kind name in uppercase with every character that is not a letter or a digit removed, or `SUBJECT` when that gives no valid label. This SHALL apply whether or not a local model is reachable.

#### Scenario: SBJ-009.a Names are replaced with placeholders
- **GIVEN** the subject `Jan Jansen` of kind `person`, no reachable local model and a reachable cloud model
- **WHEN** a workload with the `identifiers` profile is called with the text `Letter for Jan Jansen`
- **THEN** the cloud model SHALL receive `Letter for [PERSON_1]`

#### Scenario: SBJ-009.b Kinds that give no valid label
- **GIVEN** the subject `Rex` of kind `🐕`
- **WHEN** a call with the text `Rex needs a vaccination` goes to a cloud model
- **THEN** the cloud model SHALL receive `[SUBJECT_1] needs a vaccination`

#### Scenario: SBJ-009.c Identifying values are replaced
- **GIVEN** `Family car` of kind `car` with `example.plate` `XX-99-ZZ`
- **WHEN** a call with the text `Parking fine for XX-99-ZZ` goes to a cloud model
- **THEN** the cloud model SHALL receive `Parking fine for ` followed by a `CAR` placeholder, and SHALL NOT receive `XX-99-ZZ`

### Requirement: SBJ-010 Finding a subject by name
The read tool `subject.find` SHALL return at most 20 subjects of the instance that are not merged whose name or an alias contains a text, and whose kind name equals a kind when one is given, both ignoring case. Each result SHALL give the subject's id, name, kind and scope; subjects of the call's scope SHALL come first. A placeholder of a known subject SHALL find that subject (RED-007).

#### Scenario: SBJ-010.a Finding a subject by name or alias
- **GIVEN** in `Household` the subjects `Family car` of kind `car` with the alias `my car`, and `Car insurance` of kind `policy`
- **WHEN** `subject.find` is called for `Household` with the text `CAR`, and again with the text `my car` and the kind `Car`
- **THEN** the first result SHALL list both subjects with their ids, kinds and scope, and the second only `Family car`

#### Scenario: SBJ-010.b A placeholder finds the subject it hides
- **GIVEN** the subject `my car` of kind `car` in `Household`, no reachable local model, and a cloud model that answers a `Household` chat message by calling `subject.find` with the text `[CAR_1]`, and then `CAR_1`
- **WHEN** a user sends `remove the test fact from my car`
- **THEN** both calls SHALL run with the text `my car` and return `my car` with its id

#### Scenario: SBJ-010.c Subjects in other scopes are found too
- **GIVEN** the subject `Office van` of kind `car` in `Example BV`, a scope beside `Household`, and the subject `Van insurance` of kind `policy` in `Household`
- **WHEN** `subject.find` is called for `Household` with the text `van`
- **THEN** the result SHALL list `Van insurance` first, then `Office van` with scope `Example BV`
