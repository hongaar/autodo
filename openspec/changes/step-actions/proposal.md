# Action buttons on a todo's steps

## Why
A step often says "open the link in the mail" or names a code to fill in. The person then has to find the mail,
look for the link and copy it. The step itself should offer it.

## What Changes
- A step can offer up to two actions: open a site, copy a value, call a number, write a mail, open a paper.
- autodo takes every address and value from the mail itself. The model only points at a numbered link or
  attachment, or repeats a value, which is dropped unless the mail holds it word for word.
- A link whose words name another site than its address gets no button. A link to another site than the
  sender's gets one with a line saying where the mail came from.
- The requests that write steps no longer carry whole link addresses, only each link's words and site.

Scenarios added: TDO-013.a to TDO-013.e, TDO-014.a, TDO-014.b, TDO-015.a to TDO-015.d, MTR-046.a, MTR-046.b, BRF-026.a to BRF-026.c.
Modified and removed: none.

## Impact
- Constitution: P5 (less is sent to the model: no link addresses, which can hold login codes), P3 (autodo opens,
  calls and sends nothing; the person presses), P4 (each action comes from its source mail), P1 (no new outbound
  host: autodo never fetches a link). None is violated.
- No new outbound host. No new model call; the requests of `mail.extract_actions` and `todo.how` change.
- Stored todos keep working: steps without actions stay as they are.
