## ADDED Requirements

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

## MODIFIED Requirements

### Requirement: AUT-006 Proposing more autonomy
When a tool's last N actions in one scope were all kept, the assistant SHALL propose raising its level there by one step (`suggest` to `act_with_undo`, or to `act`). Kept means approved without edits at `suggest`, and applied and not undone at `act_with_undo`. N SHALL be a setting, default `10`. Only a user's approval SHALL change the level, audited. A declined proposal SHALL restart the count. Nothing SHALL be proposed above AUT-013's limits.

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

## REMOVED Requirements

### Requirement: AUT-003 Autonomy per scope and tool, inherited
**Reason**: areas are a flat list (change `flat-areas`); its inherited behaviour has no place.
**Migration**: replaced by AUT-013. Existing data is not carried over: before v1.0.0, an instance is installed fresh.
