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

### Requirement: AUT-003 Autonomy per scope and tool, inherited
Each acting tool SHALL have a level in each scope: `off`, `suggest`, `act_with_undo` or `act`. A scope SHALL use its own setting, else the nearest ancestor's, else the tool's default. A scope's page SHALL list every acting tool with its effective level and its origin (`default`, `set here` or the ancestor), and let a user set or clear it. An `external_irreversible` tool SHALL accept only `off` and `suggest`. Changes SHALL be audited.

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
When a tool's last N actions in one scope were all kept, the assistant SHALL propose raising its level there by one step (`suggest` to `act_with_undo`, or to `act`). Kept means approved without edits at `suggest`, and applied and not undone at `act_with_undo`. N SHALL be a setting, default `10`. Only a user's approval SHALL change the level, audited. A declined proposal SHALL restart the count. Nothing SHALL be proposed above AUT-003's limits.

#### Scenario: AUT-006.a Ten approvals in a row
- **GIVEN** `example.tag` at `suggest` in `Household`, and N `10`
- **WHEN** a user approves 10 of its proposals in `Household` in a row without edits
- **THEN** a proposal SHALL ask to raise `example.tag` in `Household` to `act_with_undo`, and the level SHALL stay `suggest` until a user approves it

#### Scenario: AUT-006.b An edit breaks the run
- **GIVEN** the same setup
- **WHEN** a user approves 9 proposals, edits and approves the 10th, then approves 9 more
- **THEN** no raise SHALL be proposed

#### Scenario: AUT-006.c Declining restarts the count
- **GIVEN** a pending raise proposal for `example.tag` in `Household`
- **WHEN** a user declines it and then approves 9 proposals in a row
- **THEN** no new raise SHALL be proposed, and the 10th approval SHALL propose it again

#### Scenario: AUT-006.d Irreversible tools are never proposed above suggest
- **GIVEN** an `external_irreversible` test tool at `suggest`
- **WHEN** a user approves 10 of its proposals in a row
- **THEN** no raise SHALL be proposed

### Requirement: AUT-007 Stepping down after undos
When U of a tool's last W applied actions in one scope have been undone, the tool's level in that scope SHALL be lowered by one step, from `act` to `act_with_undo` or from `act_with_undo` to `suggest`, and never below `suggest`. U and W SHALL be settings on the settings page, default `3` and `10`. The change SHALL be set on that scope, recorded in the audit log with the actor `assistant`, and shown on the briefing.

#### Scenario: AUT-007.a Three undos lower the level
- **GIVEN** `example.tag` at `act` in `Household`, and 10 applied actions of it there
- **WHEN** a user undoes 3 of them
- **THEN** `example.tag` SHALL be at `act_with_undo` in `Household`, set there, the audit log SHALL record the change with actor `assistant`, and the briefing SHALL say so

#### Scenario: AUT-007.b Never below suggest
- **GIVEN** `example.tag` at `act_with_undo` in `Household`, lowered to `suggest` after 3 undos
- **WHEN** a user undoes 3 more of its earlier applied actions
- **THEN** it SHALL stay at `suggest`
