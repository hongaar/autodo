## MODIFIED Requirements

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
