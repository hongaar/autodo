## MODIFIED Requirements

### Requirement: AUT-006 Proposing more autonomy
When a tool's last N settled actions in one scope (AUT-009) were all kept, the assistant SHALL propose raising its level there by one step (`suggest` to `act_with_undo`, or to `act`). Unsettled actions SHALL not count. N SHALL be a setting, default `10`. Only a user's approval SHALL change the level, audited. A declined proposal SHALL restart the count. A pending raise SHALL go `stale` once they are no longer all kept. Nothing SHALL be proposed above AUT-003's limits.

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

#### Scenario: AUT-006.e A raise proposed too early becomes stale
- **GIVEN** a pending proposal to raise `todo.create` in `Household`, made when its 10 todos were still open
- **WHEN** the rule of this requirement is first applied, or `alex` dismisses one of those todos as `Not something to do`
- **THEN** the proposal SHALL be `stale`, offering only rejection

## ADDED Requirements

### Requirement: AUT-008 Raise proposals explain themselves
A raise proposal SHALL show, wherever proposals are shown: a question naming the tool's plain label and the area (`More freedom for “Add a todo” in Joram?`); the evidence in plain words, linking to those actions; `Now`, with the current level's label and effect; `If you approve`, with the new level's label and effect, where it applies, where to change it back, and that it steps down by itself (AUT-007); and `If you reject`, with when it may ask again.

#### Scenario: AUT-008.a The proposal says what each choice does
- **GIVEN** a proposal to raise `todo.create` in `Household` from `act_with_undo` to `act`, after `alex` marked 10 of its todos done
- **WHEN** `alex` opens Waiting for you
- **THEN** it SHALL show `More freedom for “Add a todo” in Household?`, the evidence `You marked the last 10 todos it added in Household done, without changing or dismissing any`, `Now: Do it, I can undo`, `If you approve: Just do it`, that it can be changed back in the settings of `Household`, and `If you reject` with when it may ask again

### Requirement: AUT-009 When an action is settled
At `suggest`, an action SHALL settle when a user decides it, kept when approved without edits. At `act_with_undo`, it SHALL settle as its tool declares. `todo.create` SHALL settle as kept when its todo is done or dismissed as `Already handled`, and as not kept when undone, edited, or dismissed for any other reason or none; an open todo SHALL be unsettled. A tool that declares nothing SHALL settle as kept after D days applied and not undone, D a setting, default `7`, and as not kept when undone.

#### Scenario: AUT-009.a Unreviewed todos don't count
- **GIVEN** `todo.create` at `act_with_undo` in `Household`, and N `10`
- **WHEN** a mail sweep creates 12 todos in `Household` and nobody touches them
- **THEN** no raise SHALL be proposed

#### Scenario: AUT-009.b Done todos count
- **GIVEN** the 12 todos of AUT-009.a
- **WHEN** `alex` marks 9 of them done, dismisses 1 as `Already handled`, and leaves 2 open
- **THEN** a proposal SHALL ask to raise `todo.create` in `Household` to `act`, and had `alex` dismissed one of the 10 as `Not something to do` instead, no raise SHALL be proposed

#### Scenario: AUT-009.c Other tools settle after the waiting period
- **GIVEN** `example.tag` at `act_with_undo` in `Household`, N `10` and D `7`, and 10 of its actions applied on `2027-02-01`
- **WHEN** the assistant checks on `2027-02-05` and again on `2027-02-08`, with none undone
- **THEN** no raise SHALL be proposed on `2027-02-05`, and one SHALL be proposed on `2027-02-08`

### Requirement: AUT-010 Raise proposals in plain words
A raise proposal SHALL have one optional field, `Tell the assistant why`, saved as the reason of the decision's episode (MEM-003). Internal tool and level names SHALL appear only under Technical details (UIX-003).

#### Scenario: AUT-010.a No internal names
- **GIVEN** a proposal to raise `todo.create` in `Household` from `act_with_undo` to `act`
- **WHEN** `alex` opens Home and Waiting for you without expanding anything
- **THEN** no visible text SHALL contain `todo.create`, `autonomy.raise`, `act_with_undo` or ` act `, and Technical details SHALL show `todo.create` and `act`

#### Scenario: AUT-010.b The reason is kept
- **WHEN** `alex` rejects a proposal to raise `todo.create` in `Household` with `Tell the assistant why` set to `I want to see todos first for a while`
- **THEN** the scope's episode `rejected` for the proposal SHALL hold that text as its reason, and the level SHALL be unchanged
