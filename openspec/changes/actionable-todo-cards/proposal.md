## Why
A todo card on Today did not say how to get it done. Its main button was the done button, the way in was a
small `How`, and an opened card often showed only where the todo came from. `Change how this works` only led
to the Back office. From an opened mail, the button repeated the whole todo title and only went to Today
(#297).

## What changes
- A todo card's main button opens it; its done words are the second action. `How` and the light/heavy split
  of todo cards go (BRF-010).
- An opened card leads with `How to do it`: steps, the go-there link, values to copy (BRF-012).
- `mail.extract_actions` asks for steps for every todo, from the mail and the area's facts and rules (MTR-019).
- A todo without steps gets them once, when its card is first opened, from the new workload `todo.how`, and
  keeps them (TDO-012).
- `Change how this works` on a todo card shows choices on the card, each recorded where it takes effect, with
  Undo: todos from mail in this area, no more todos from this sender, and the user's own how-to (BRF-016,
  CFG-019).
- An opened mail with a todo links to that card, opened on Today, with `Go to todo` (MTR-022, MTR-024).

## Constitution check
- P2/P5: `todo.how` goes through the gateway like every workload: the area's context, the mail summary of
  MTR-002 (no HTML, no attachment bytes), redaction as configured. No new outbound host: it uses the chosen AI
  model.
- P3/P7: the choices change only autodo's own settings and rules, each audited and undoable. Steps are advice;
  autodo still sends, pays and signs nothing.

## Scenarios
- Modified: BRF-010.b, BRF-012 (requirement text), CFG-019 (requirement text), MTR-019 (requirement text),
  MTR-022 (requirement text), MTR-024 (requirement text)
- Added: BRF-010.d, BRF-012.c, BRF-016.a, BRF-016.b, BRF-016.c, TDO-012.a, TDO-012.b, MTR-019.c, MTR-024.b

Issue: #297. Owner approval of the plan and prototype: issue comment 7679121227.
