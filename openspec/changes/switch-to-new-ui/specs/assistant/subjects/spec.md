## MODIFIED Requirements

### Requirement: SBJ-005 Deterministic resolution
When a subject is created with a fact whose key identifies subjects, and a subject that is not merged already has a current fact with that key and the same value, ignoring case, spaces and dashes, the existing subject SHALL be returned and no new one created. A new subject whose name equals an existing subject's name of the same kind, ignoring case, SHALL be created and flagged as a possible duplicate of it.

#### Scenario: SBJ-005.a An identifying fact resolves
- **GIVEN** the subject `Family car` with `example.plate` `XX-99-ZZ`
- **WHEN** the assistant creates the subject `Car` with `example.plate` `xx 99 zz`
- **THEN** `Family car` SHALL be returned, and no new subject SHALL exist

#### Scenario: SBJ-005.b A name match is only flagged
- **GIVEN** the subject `Jan Jansen` of kind `person`
- **WHEN** the assistant creates `jan jansen` of kind `person` without identifying facts
- **THEN** a second subject SHALL exist, flagged as a possible duplicate of `Jan Jansen`

### Requirement: SBJ-001 Subjects
A subject SHALL be an item of kind `subject` with a display name of 1 to 200 characters, a subject kind, and exactly one scope, the one that administers it. Subject kinds SHALL be data: a name of 1 to 40 characters, unique ignoring case, created by a user or by the assistant. No behaviour SHALL depend on a subject kind's name, apart from the redaction label it gives (SBJ-009).

#### Scenario: SBJ-001.a A user creates a subject
- **WHEN** `alex` creates the subject `Jan Jansen` of the new kind `person` in `Household`
- **THEN** the subject `Jan Jansen` SHALL exist with kind `person` and scope `Household`, the kind `person` SHALL exist, and the action log SHALL record a `subject.create` action by `user:alex`

#### Scenario: SBJ-001.b Kind names carry no behaviour
- **GIVEN** two subjects with the same name, scope, facts and links, one of kind `car` and one of kind `kind 2`
- **WHEN** the context of an item about each is built for the same workload, and their deadlines are listed
- **THEN** the two contexts SHALL be equal apart from the kind names and ids, and so SHALL the deadlines

### Requirement: SBJ-002 Well-known keys
Modules SHALL register well-known fact keys: a lowercase dotted name, an optional label of 1 to 60 characters for people to read, a value type (`date`, `text`, `money` or `identifier`), a default sensitivity, whether it identifies a subject, whether its values are redacted, and an optional deadline rule with a lead time in days. Duplicate keys SHALL be refused at start. A keyed fact's value SHALL parse as its type. `identifier` keys SHALL always be sensitive.

#### Scenario: SBJ-002.a Keys are listed
- **GIVEN** a test module that registers `example.expiry` with the label `Example expires` as a `date` with a deadline rule of 30 days, and `example.plate` as an identifying, redacted `text`
- **WHEN** the keys are listed
- **THEN** both SHALL be there with their attributes, the label of `example.expiry`, and the module's name

#### Scenario: SBJ-002.b Values must parse
- **WHEN** a fact with key `example.expiry` and value `next spring` is stored
- **THEN** it SHALL be refused as `not a date`, and nothing SHALL be written

#### Scenario: SBJ-002.c Identifiers are always sensitive
- **WHEN** a module registers an `identifier` key with a default sensitivity of `not sensitive`, or a user clears the sensitive flag of a fact with an `identifier` key
- **THEN** the registration SHALL be refused at start, and the user's change SHALL be refused as `identifier`

### Requirement: SBJ-003 Facts about a subject
Facts anchored to a subject (MEM-001) SHALL belong to the subject's scope and show where the subject is shown (SRH-015). A subject SHALL have at most one current fact per well-known key: storing a new value for the key SHALL replace the current fact, and the replaced one SHALL stay visible in the fact's history. Facts without a key SHALL be kept side by side.

#### Scenario: SBJ-003.a A new value replaces the current one
- **GIVEN** the subject `XX-99-ZZ` with the fact `example.expiry` `2027-03-01`
- **WHEN** the fact `example.expiry` `2028-03-01` is stored for it
- **THEN** `2028-03-01` SHALL be the current fact, and the history SHALL hold `2027-03-01` replaced

### Requirement: SBJ-006 Create, merge and move
`subject.create`, `subject.merge` and `subject.move_scope` SHALL be `internal` acting tools with default level `act`, logged and undoable (ACT-005). A merge SHALL move one subject's links and facts onto another, keep its name as an alias there, and leave it as a redirect for new links and facts. Undoing a merge SHALL restore both. A move SHALL change the scope of the subject and its facts, not of the items linking to it.

#### Scenario: SBJ-006.a Merging
- **GIVEN** the subjects `J. Jansen` with one fact and one link, and `Jan Jansen` with one fact
- **WHEN** `J. Jansen` is merged into `Jan Jansen`
- **THEN** `Jan Jansen` SHALL have both facts, the link and the alias `J. Jansen`, and `J. Jansen` SHALL lead to `Jan Jansen`

#### Scenario: SBJ-006.b Undoing a merge
- **GIVEN** the merge from SBJ-006.a
- **WHEN** a user undoes it
- **THEN** each subject SHALL have its own fact again, `J. Jansen` its link, and `Jan Jansen` SHALL no longer have the alias

#### Scenario: SBJ-006.c Moving a subject
- **GIVEN** the subject `Family car` in `Household` with one fact, and a document in `Household` about it
- **WHEN** it is moved to `Example BV`
- **THEN** the subject and its fact SHALL belong to `Example BV`, the document SHALL stay in `Household`, and the action SHALL be logged and undoable

## REMOVED Requirements

### Requirement: SBJ-007 Subject and subjects pages
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: People and things are found in Find (SRH-015) and listed in What I know (CFG-010). Merging and moving by hand is a Backlog issue.

