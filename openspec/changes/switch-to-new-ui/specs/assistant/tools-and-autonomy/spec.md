## MODIFIED Requirements

### Requirement: AUT-004 What each level does
When the assistant calls an acting tool for a scope, the effective level SHALL decide: `off`, the tool SHALL NOT run and the caller SHALL get `off`; `suggest`, a proposal SHALL be recorded (ACT-003); `act_with_undo`, the action SHALL be applied and offered for undo (ACT-005); `act`, it SHALL be applied and logged. All but `off` SHALL be in the action log (ACT-001). Actions a user starts SHALL be applied directly, with the user as actor.

#### Scenario: AUT-004.a Off
- **GIVEN** `example.tag` at `off` in `Household`
- **WHEN** the assistant calls it for `Household`
- **THEN** nothing SHALL be applied, no action SHALL be recorded, and the caller SHALL receive the result `off`

#### Scenario: AUT-004.b Suggest
- **GIVEN** `example.tag` at `suggest` in `Household`
- **WHEN** the assistant calls it for `Household` with a reason
- **THEN** nothing SHALL be applied, and the proposal queue SHALL show the action as `proposed` with its reason

#### Scenario: AUT-004.c Act with undo
- **GIVEN** `example.tag` at `act_with_undo` in `Household`
- **WHEN** the assistant calls it for `Household`
- **THEN** the action SHALL be applied and recorded as `applied`, and the next briefing SHALL list it with an undo button

#### Scenario: AUT-004.d Act
- **GIVEN** `example.tag` at `act` in `Household`
- **WHEN** the assistant calls it for `Household`
- **THEN** the action SHALL be applied and recorded as `applied`, and the briefing SHALL count it without an undo button

### Requirement: AUT-001 Tools are registered
Modules and adapters SHALL register tools with a unique name, a description, an input JSON schema and a kind, `read` or `act`. An acting tool SHALL declare an effect class (`internal`, `external_reversible` or `external_irreversible`) and a default level, and unless irreversible an inverse. No class exists for moving money (constitution P3). Invalid declarations SHALL be refused at start. A tool SHALL run only with input matching its schema.

#### Scenario: AUT-001.a Registered tools are listed
- **GIVEN** a test module that registers the read tool `example.search` and the `internal` acting tool `example.tag` with default level `act_with_undo`
- **WHEN** the tools are listed
- **THEN** both SHALL be there with their kind, `example.tag` with effect class `internal` and default `act_with_undo`, and both with the module's name

#### Scenario: AUT-001.b An acting tool without an inverse is refused
- **WHEN** a module registers an `external_reversible` tool without an inverse, or an acting tool with the effect class `payment`
- **THEN** the instance SHALL refuse the registration with a message that names the tool and the problem, and the tool SHALL NOT be registered

#### Scenario: AUT-001.c Input must match the schema
- **WHEN** a tool is called with input that does not match its schema
- **THEN** the call SHALL fail as `invalid input` naming the field, nothing SHALL be applied, and no action SHALL be recorded as applied

### Requirement: AUT-010 The level of a kind
Each kind SHALL have one level on the instance, `ask` or `do`, which an area can override (AUT-013). A kind set by hand SHALL keep that level; otherwise `ask_first` SHALL give `ask`, `when_sure` SHALL give `do` for `sure` kinds and `ask` for `less_sure` ones, and `whenever_can` SHALL give `do`. An `external_irreversible` kind SHALL always be `ask`. `ask` SHALL act as `suggest` and `do` as `act_with_undo` (AUT-004).

#### Scenario: AUT-010.a The setting decides
- **GIVEN** the `sure` kind `example.file` and the `less_sure` kind `example.rename`, neither set by hand
- **WHEN** the setting is `when_sure`, then `whenever_can`, then `ask_first`
- **THEN** `example.file` SHALL be `do`, `do`, `ask`, and `example.rename` SHALL be `ask`, `do`, `ask`

#### Scenario: AUT-010.b Set by hand wins
- **GIVEN** `example.file` set by hand to `ask`, and the setting `whenever_can`
- **WHEN** the assistant calls `example.file`
- **THEN** a proposal SHALL be recorded and nothing applied

#### Scenario: AUT-010.c Irreversible kinds always ask
- **GIVEN** an `external_irreversible` kind and the setting `whenever_can`
- **WHEN** a user sets that kind by hand to `do`
- **THEN** the request SHALL be refused as `locked`, and the kind SHALL stay `ask`

#### Scenario: AUT-010.d An area overrides the setting
- **GIVEN** the `sure` kind `example.file`, the setting `when_sure`, and `Business` set to `suggest` for it
- **WHEN** the assistant calls `example.file` for `Business` and for `Household`
- **THEN** the call for `Business` SHALL be recorded as a proposal, and the call for `Household` SHALL be applied

#### Scenario: AUT-010.e Without an override, the setting decides
- **GIVEN** the kind `example.file` with no scope setting anywhere
- **WHEN** the level of `example.file` in `Household` is read with the setting `when_sure`, and then with `ask_first`
- **THEN** it SHALL be `act_with_undo` and then `suggest`, with the origin `default`

### Requirement: AUT-013 Autonomy per area and tool
Each acting tool SHALL have a level in each area: `off`, `suggest`, `act_with_undo` or `act`. An area SHALL use its own setting, else the kind's level (AUT-010) for a tool with a place, else the tool's default. Each tool's effective level in an area SHALL come with its origin (`default` or `set here`), and a user SHALL be able to set or clear the area's own level. An `external_irreversible` tool SHALL accept only `off` and `suggest`. Changes SHALL be audited.

#### Scenario: AUT-013.a An area's own level, and clearing it
- **GIVEN** the tool `example.tag` with default `act_with_undo`, and the areas `Household` and `Garden` with no setting
- **WHEN** a user sets `Household` to `suggest` for `example.tag`, the level in `Garden` is read, and later the setting of `Household` is cleared
- **THEN** `Household` SHALL have `suggest`, `set here`, `Garden` SHALL have `act_with_undo`, `default`, `Household` SHALL then have `act_with_undo`, `default`, and the audit log SHALL record both changes

#### Scenario: AUT-013.b Irreversible tools stay at suggest or below
- **GIVEN** an `external_irreversible` test tool
- **WHEN** a user sets it to `act_with_undo` or `act` on an area
- **THEN** it SHALL be refused, and the level SHALL NOT change

#### Scenario: AUT-013.c An area overrides the setting
- **GIVEN** the `sure` kind `example.file`, the setting `when_sure`, and `Business` set to `suggest` for it
- **WHEN** the assistant calls `example.file` for `Business` and for `Household`
- **THEN** the call for `Business` SHALL be recorded as a proposal, and the call for `Household` SHALL be applied

#### Scenario: AUT-013.d Without an override, the setting decides
- **GIVEN** the kind `example.file` with no area setting anywhere
- **WHEN** the level of `example.file` in `Household` is read with the setting `when_sure`, and then with `ask_first`
- **THEN** it SHALL be `act_with_undo` and then `suggest`, with the origin `default`

