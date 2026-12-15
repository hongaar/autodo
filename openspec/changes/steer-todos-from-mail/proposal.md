## Why
People see autodo's guess right where it lands: a todo made from a mail, or a mail left without one. Today the
only way to correct a wrong todo is hidden under "Change how this works", worded as "This isn't for me", and a
mail without a todo can't get one at all. Issue #376 lets people steer which mail becomes a todo from both sides.

## What changes
- "Change how this works" is renamed `Improve this`, here and on receipt lines and shelves (CFG-019).
- A card's drop action sits beside `Improve this`, not inside it; a card with nothing else to improve shows only
  the drop action. For a todo from mail it is named `Don't make todos like this`.
- Undoing a dropped todo from mail puts back the example of what stands for its mail.
- An opened mail without an open todo offers `Make a todo from this`: autodo writes one todo from the mail (the
  todo mode and maximum of the area don't stop it), the mail becomes an action mail (a correction of its sort),
  and the mail becomes an example with that todo. Undo removes the todo, puts the mail back as it was sorted, and
  the example goes back to what stands.

## Lane
Full lane by the letter, since BRF-017 is replaced by BRF-021 (OpenSpec can't retitle a scenario) and CFG-019 is
renamed; otherwise a small change inside existing capabilities. Same workload (`mail.extract_actions`), same model
policy and egress, no new outbound host. The owner approved the plan and prototype, which this records, in the
project thread (issue #376).

## Constitution check
- P3/P7 (effects, action log): the todo is made through the `todo.create` tool with the user as actor, so it is
  in the action log and undone through it. No external effect.
- P2/P5 (privacy, egress): the extraction request is the existing `mail.extract_actions` request with one more
  fixed sentence; redaction and the egress log apply as before.
- No other principle is touched; none is violated.

## Scenario IDs
- Modified: BRF-011.d; CFG-019 renamed (CFG-019.a unchanged)
- Removed: BRF-017 (.a-.d), replaced by BRF-021 (.a-.c the same, .d new)
- Added: BRF-011.e, BRF-021.a-d, MTR-025.b, MTR-033.a, MTR-033.b, MTR-033.c
- Renamed requirement: CFG-019 (`Improve this`)
