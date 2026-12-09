## ADDED Requirements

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
Each kind SHALL have one level on the instance, `ask` or `do`, which an area can override (AUT-003). A kind set by hand SHALL keep that level; otherwise `ask_first` SHALL give `ask`, `when_sure` SHALL give `do` for `sure` kinds and `ask` for `less_sure` ones, and `whenever_can` SHALL give `do`. An `external_irreversible` kind SHALL always be `ask`. `ask` SHALL act as `suggest` and `do` as `act_with_undo` (AUT-004).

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

## MODIFIED Requirements

### Requirement: AUT-003 Autonomy per scope and tool, inherited
Each acting tool SHALL have a level in each scope: `off`, `suggest`, `act_with_undo` or `act`. A scope SHALL use its own setting, else the nearest ancestor's, else the kind's level (AUT-010) for a tool with a place, else the tool's default. A scope's page SHALL list every acting tool with its effective level and its origin (`default`, `set here` or the ancestor), and let a user set or clear it. An `external_irreversible` tool SHALL accept only `off` and `suggest`. Changes SHALL be audited.

#### Scenario: AUT-003.a A child inherits its parent's level
- **GIVEN** the tool `example.tag` with default `act_with_undo`, the scope `Household` set to `suggest` for it, and its child `Garden` with no setting
- **WHEN** a user opens the page of `Garden`
- **THEN** `example.tag` SHALL show `suggest`, inherited from `Household`

#### Scenario: AUT-003.b A child overrides, and clearing restores inheritance
- **GIVEN** the same scopes
- **WHEN** a user sets `Garden` to `off` for `example.tag`, and later clears that setting
- **THEN** `Garden` SHALL first show `off`, `set here`, then `suggest` inherited from `Household`, and the audit log SHALL record both changes

#### Scenario: AUT-003.c Irreversible tools stay at suggest or below
- **GIVEN** an `external_irreversible` test tool
- **WHEN** a user sets it to `act_with_undo` or `act` on a scope
- **THEN** the page SHALL say that this tool needs an approval for each action, and the level SHALL NOT change

#### Scenario: AUT-003.d An area overrides the setting
- **GIVEN** the `sure` kind `example.file`, the setting `when_sure`, and `Business` set to `suggest` for it
- **WHEN** the assistant calls `example.file` for `Business` and for `Household`
- **THEN** the call for `Business` SHALL be recorded as a proposal, and the call for `Household` SHALL be applied

#### Scenario: AUT-003.e Without an override, the setting decides
- **GIVEN** the kind `example.file` with no scope setting anywhere
- **WHEN** a user opens the page of `Household` with the setting `when_sure`, and then with `ask_first`
- **THEN** `example.file` SHALL show `act_with_undo` and then `suggest`, with the origin `default`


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
When U of a kind's last W actions that autodo applied on its own in one area have been put back by a user, the level they came from SHALL be lowered to `ask`: that area's override (AUT-003) if it has one, else the kind's level, marked stepped down, which counts as set by hand until reset. U and W SHALL be settings, default `3` and `10`. The change SHALL be recorded in the audit log with the actor `assistant` and SHALL be a line on the receipt (ACT-009).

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
