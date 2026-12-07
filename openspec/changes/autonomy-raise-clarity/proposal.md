## Why

A proposal to raise autonomy currently reads `Raise todo.create to act`, with the reason `The last 10
actions of todo.create in Joram were all kept.` and two unexplained fields, `Note` and `Why not?`.
1. It uses internal names (`todo.create`, `act`), which UIX-003 forbids.
2. At `Do it, I can undo` (`act_with_undo`), AUT-006 counts an action as kept as soon as it is applied and not
   undone. So 10 todos made in one sweep count as 10 kept actions before anyone has looked at them, and the
   raise is proposed right away.
3. It doesn't say what approving or rejecting does.

## What Changes

- **MODIFIED AUT-006**: a raise is proposed after N *settled* kept actions. Unsettled actions don't count, and
  a pending raise goes `stale` once its evidence no longer holds.
- **ADDED AUT-009 When an action is settled**: at `act_with_undo`, a tool declares how its outcome settles.
  `todo.create` is kept when the todo is done or dismissed as `Already handled`. It is not kept when it is
  undone, edited, or dismissed for any other reason. It is unsettled while open. Tools that declare nothing
  settle as kept after D days (default 7) without an undo.
- **ADDED AUT-008 Raise proposals explain themselves**: a plain title (`More freedom for “Add a todo” in
  Joram?`), the evidence in plain words with a link to the actions, and three blocks: `Now`, `If you
  approve` and `If you reject`.
- **ADDED AUT-010 Raise proposals in plain words**: one optional field, `Tell the assistant why`, saved as
  the reason of the decision. Internal names appear only under Technical details.

## Capabilities

### Modified Capabilities
- `assistant/tools-and-autonomy`: AUT-006 modified; AUT-008, AUT-009 and AUT-010 added.

## Scenario IDs

| ID | Status |
|---|---|
| AUT-006.a–d | text unchanged, requirement modified |
| AUT-006.e A raise proposed too early becomes stale | added |
| AUT-008.a The proposal says what each choice does | added |
| AUT-009.a Unreviewed todos don't count | added |
| AUT-009.b Done todos count | added |
| AUT-009.c Other tools settle after the waiting period | added |
| AUT-010.a No internal names | added |
| AUT-010.b The reason is kept | added |

## Constitution check

- **P16 Accountable autonomy**: makes "the assistant may propose more autonomy, but a user confirms it"
  meaningful, because the proposal now rests on reviewed outcomes and explains itself. Levels still change
  only on a user's approval. AUT-005 and the limits of AUT-003 are untouched.
- **P3**: no effect classes change. No LLM egress and no new host.
- No principle is violated.

## Dependency

Uses the dismissal reasons of change `mail-tuning` (TDO-009). Apply `mail-tuning` first, or add the reasons
here if this change goes first.

## Impact

`src/autodo/core/assistant/tools.py` (an optional outcome rule on `Tool`), `src/autodo/assistant.py`
(`_kept`, `_after_decision`, stale check, a new number setting), `src/autodo/todos.py` (the rule for
`todo.create`), the proposal partial in `adapters/web/templates/ui.html`, and glossary texts in
`adapters/web/ui.py`.
