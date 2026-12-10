# assistant/tools-and-autonomy Specification

## Purpose

How the assistant acts (constitution P3, P16, ADR 0010): modules and adapters register typed tools, acting tools
declare an effect class, and an autonomy level per scope and tool decides whether an action is applied, proposed
or not taken. Hard limits are enforced in core, whatever the level.

## Requirements

### Requirement: AUT-001 Tools are registered
Modules and adapters SHALL register tools with a unique name, a description, an input JSON schema and a kind, `read` or `act`. An acting tool SHALL declare an effect class (`internal`, `external_reversible` or `external_irreversible`) and a default level, and unless irreversible an inverse. No class exists for moving money (constitution P3). Invalid declarations SHALL be refused at start. A tools page SHALL list every tool. A tool SHALL run only with input matching its schema.

#### Scenario: AUT-001.a Registered tools are listed
- **GIVEN** a test module that registers the read tool `example.search` and the `internal` acting tool `example.tag` with default level `act_with_undo`
- **WHEN** a user opens the tools page
- **THEN** both SHALL be listed with their kind, `example.tag` with effect class `internal` and default `act_with_undo`, and both with the module's name

#### Scenario: AUT-001.b An acting tool without an inverse is refused
- **WHEN** a module registers an `external_reversible` tool without an inverse, or an acting tool with the effect class `payment`
- **THEN** the instance SHALL refuse the registration with a message that names the tool and the problem, and the tool SHALL NOT be listed

#### Scenario: AUT-001.c Input must match the schema
- **WHEN** a tool is called with input that does not match its schema
- **THEN** the call SHALL fail as `invalid input` naming the field, nothing SHALL be applied, and no action SHALL be recorded as applied

### Requirement: AUT-002 Read tools
Read tools SHALL change nothing and SHALL always be allowed, whatever the autonomy settings. A read tool's result SHALL never contain a sensitive fact (MEM-004), because results are passed to models.

#### Scenario: AUT-002.a Read tools leave out sensitive facts
- **GIVEN** the scope `Household` with the sensitive fact `Alarm code is 4321` and the fact `Bin day is Tuesday`
- **WHEN** the core read tool that searches memory is called for `Household` with the text `is`
- **THEN** the result SHALL contain `Bin day is Tuesday` and SHALL NOT contain `Alarm code is 4321`

### Requirement: AUT-004 What each level does
When the assistant calls an acting tool for a scope, the effective level SHALL decide: `off`, the tool SHALL NOT run and the caller SHALL get `off`; `suggest`, a proposal SHALL be recorded (ACT-003); `act_with_undo`, the action SHALL be applied and offered for undo on the briefing (BRF-002); `act`, it SHALL be applied and logged. All but `off` SHALL be in the action log (ACT-001). Actions a user starts SHALL be applied directly, with the user as actor.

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

### Requirement: AUT-005 Hard limits in core
Whatever level is stored or proposed, an `external_irreversible` action SHALL only be applied after a user approves that one action, and an approval SHALL apply to that action only. These limits SHALL be enforced where actions are applied, not only where levels are set.

#### Scenario: AUT-005.a An irreversible action always waits
- **GIVEN** an `external_irreversible` test tool whose stored level in `Household` is `act`, written directly to the store
- **WHEN** the assistant calls it for `Household` twice
- **THEN** both SHALL be recorded as `proposed`, the tool SHALL NOT run, and approving the first SHALL run it once and leave the second `proposed`

### Requirement: AUT-006 Proposing more autonomy
When a kind at `ask` had its last N proposals approved without edits, autodo SHALL offer, in What I may do (AUT-012) and nowhere else, to do that kind on its own. Only a user accepting the offer SHALL change the level, to `do` set by hand, audited. A declined offer SHALL restart the count. N SHALL be a setting, default `10`. Nothing SHALL be offered for an `external_irreversible` kind, and no offer SHALL be a proposal or a card on Today.

#### Scenario: AUT-006.a Ten approvals in a row
- **GIVEN** `example.rename` at `ask`, and N `10`
- **WHEN** a user approves 10 of its proposals in a row without edits
- **THEN** What I may do SHALL offer to do `example.rename` on its own, Today SHALL show no card for it, and the level SHALL stay `ask` until a user accepts

#### Scenario: AUT-006.b An edit breaks the run
- **GIVEN** the same setup
- **WHEN** a user approves 9 proposals, edits and approves the 10th, then approves 9 more
- **THEN** nothing SHALL be offered

#### Scenario: AUT-006.c Declining restarts the count
- **GIVEN** an offer for `example.rename`
- **WHEN** a user declines it and then approves 9 proposals in a row
- **THEN** nothing SHALL be offered, and the 10th approval SHALL offer it again

#### Scenario: AUT-006.d Irreversible tools are never proposed above suggest
- **GIVEN** an `external_irreversible` kind
- **WHEN** a user approves 10 of its proposals in a row
- **THEN** nothing SHALL be offered

### Requirement: AUT-007 Stepping down after undos
When U of a kind's last W actions that autodo applied on its own in one area have been put back by a user, the level they came from SHALL be lowered to `ask`: that area's override (AUT-013) if it has one, else the kind's level, marked stepped down, which counts as set by hand until reset. U and W SHALL be settings, default `3` and `10`. The change SHALL be recorded in the audit log with the actor `assistant` and SHALL be a line on the receipt (ACT-009).

#### Scenario: AUT-007.a Three undos lower the level
- **GIVEN** `example.file` at `do`, and 10 actions of it that autodo applied on its own
- **WHEN** a user puts back 3 of them
- **THEN** `example.file` SHALL be `ask`, marked stepped down, the audit log SHALL record the change with actor `assistant`, and the receipt SHALL hold a line for it

#### Scenario: AUT-007.b Never below suggest
- **GIVEN** `example.file` stepped down to `ask`
- **WHEN** a user puts back 3 more of its earlier actions
- **THEN** it SHALL stay `ask`, and no second line SHALL be added to the receipt

#### Scenario: AUT-007.c Reset after stepping down
- **GIVEN** `example.file` stepped down to `ask`, and the setting `when_sure`
- **WHEN** a user resets it
- **THEN** it SHALL be `do` again, and the count of put back actions SHALL start over

#### Scenario: AUT-007.d An area override steps down in its area
- **GIVEN** `example.file` with `Business` set to `act_with_undo` for it, and 10 actions of it there that autodo applied on its own
- **WHEN** a user puts back 3 of them
- **THEN** `Business` SHALL be set to `suggest` for it, and the kind's level for other areas SHALL NOT change

### Requirement: AUT-008 Kinds of action
An acting tool that the person should see as a kind of action SHALL declare its place (`mail`, `papers` or `money`), a stable name code for the frontend's words, and whether autodo is `sure` or `less_sure` in it. A tool without a place SHALL keep its declared default level and SHALL NOT be listed as a kind. A place on an `external_irreversible` tool SHALL be allowed; a `less_sure` mark on it SHALL change nothing.

#### Scenario: AUT-008.a A kind is declared
- **GIVEN** a test module that registers the `internal` tool `example.file` with place `papers`, name code `file_paper` and `sure`
- **WHEN** the instance starts
- **THEN** `example.file` SHALL be a kind of action under Papers, marked `sure`

#### Scenario: AUT-008.b An unknown place is refused
- **WHEN** a module registers an acting tool with the place `garden`
- **THEN** the instance SHALL refuse the registration naming the tool and the place

### Requirement: AUT-009 How much I do on my own
The instance SHALL have one setting for how much autodo does on its own: `ask_first`, `when_sure` or `whenever_can`. A new instance SHALL start at `when_sure`. A user SHALL be able to change it; each change SHALL be recorded in the audit log and SHALL take effect for the next action.

#### Scenario: AUT-009.a A new instance
- **GIVEN** a new instance
- **WHEN** a user reads the setting
- **THEN** it SHALL be `when_sure`

#### Scenario: AUT-009.b Changing it
- **WHEN** `alex` sets it to `ask_first`
- **THEN** it SHALL be `ask_first`, and the audit log SHALL record the change by `user:alex`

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
- **WHEN** a user opens the page of `Household` with the setting `when_sure`, and then with `ask_first`
- **THEN** `example.file` SHALL show `act_with_undo` and then `suggest`, with the origin `default`

### Requirement: AUT-011 Setting kinds by hand, and back
A user SHALL be able to set a kind by hand to `ask` or `do`, set every kind of one place at once, and reset a kind or all kinds to follow the setting. Each change SHALL be recorded in the audit log, one entry per kind, naming the user.

#### Scenario: AUT-011.a A whole place at once
- **GIVEN** three kinds under Mail, one of them `external_irreversible`
- **WHEN** `alex` sets Mail to `ask`
- **THEN** the two others SHALL be `ask`, set by hand, the irreversible one SHALL stay `ask` and locked, and the audit log SHALL hold two entries

#### Scenario: AUT-011.b Reset
- **GIVEN** `example.rename` set by hand to `do`, and the setting `when_sure`
- **WHEN** `alex` resets it
- **THEN** it SHALL no longer be set by hand, and SHALL be `ask`

### Requirement: AUT-012 What I may do, as data
An API for the Back office SHALL return the setting, and every kind grouped by place with its name code, level, whether it is set by hand, stepped down (AUT-007) or offered more (AUT-006), the areas that override it with their level, and, for a locked kind, the lock (`always_ask` with the reason code `cannot_undo`). It SHALL also return the fixed row `never` for paying or moving money under Money, which no call SHALL change.

#### Scenario: AUT-012.a The answer
- **GIVEN** the setting `when_sure`, `example.file` set by hand to `ask`, and an `external_irreversible` kind under Mail
- **WHEN** the Back office asks what autodo may do
- **THEN** the answer SHALL hold `when_sure`, `example.file` as `ask` set by hand, the irreversible kind as `ask` with the lock `always_ask`, and the row `never` under Money

#### Scenario: AUT-012.b Paying cannot be switched on
- **WHEN** a request sets the row `never` to `do` or `ask`
- **THEN** it SHALL be refused as `locked`, and nothing SHALL change

### Requirement: AUT-013 Autonomy per area and tool
Each acting tool SHALL have a level in each area: `off`, `suggest`, `act_with_undo` or `act`. An area SHALL use its own setting, else the kind's level (AUT-010) for a tool with a place, else the tool's default. An area's page SHALL list every acting tool with its effective level and its origin (`default` or `set here`), and let a user set or clear it. An `external_irreversible` tool SHALL accept only `off` and `suggest`. Changes SHALL be audited.

#### Scenario: AUT-013.a An area's own level, and clearing it
- **GIVEN** the tool `example.tag` with default `act_with_undo`, and the areas `Household` and `Garden` with no setting
- **WHEN** a user sets `Household` to `suggest` for `example.tag`, opens the page of `Garden`, and later clears the setting of `Household`
- **THEN** `Household` SHALL show `suggest`, `set here`, `Garden` SHALL show `act_with_undo`, `default`, `Household` SHALL then show `act_with_undo`, `default`, and the audit log SHALL record both changes

#### Scenario: AUT-013.b Irreversible tools stay at suggest or below
- **GIVEN** an `external_irreversible` test tool
- **WHEN** a user sets it to `act_with_undo` or `act` on an area
- **THEN** the page SHALL say that this tool needs an approval for each action, and the level SHALL NOT change

#### Scenario: AUT-013.c An area overrides the setting
- **GIVEN** the `sure` kind `example.file`, the setting `when_sure`, and `Business` set to `suggest` for it
- **WHEN** the assistant calls `example.file` for `Business` and for `Household`
- **THEN** the call for `Business` SHALL be recorded as a proposal, and the call for `Household` SHALL be applied

#### Scenario: AUT-013.d Without an override, the setting decides
- **GIVEN** the kind `example.file` with no area setting anywhere
- **WHEN** a user opens the page of `Household` with the setting `when_sure`, and then with `ask_first`
- **THEN** `example.file` SHALL show `act_with_undo` and then `suggest`, with the origin `default`
