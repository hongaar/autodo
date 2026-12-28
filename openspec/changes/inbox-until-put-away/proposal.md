# Mail stays in the inbox until it is put away

## Why
With tidying on, mail for reading (`fyi`, `document`) is marked read and moved to the archive the moment it is
sorted, before anyone read it. `Put it away` came later and was made local to autodo, because the mailbox had
already been tidied. So the inbox in the user's mail app and `For reading` in autodo disagree.

## What changes
One rule: **a mail leaves the inbox when it is put away in autodo.**
- Sorting only moves `noise`. Other mail gets its labels and stays in `INBOX`, unread if it was unread.
- `Put it away` and `Put all away` mark the mail read and move it to the completed folder, at once and as the
  user's own action. Undo brings it back, unread.
- Closing the last todo of a mail does the same, now for every mail that this puts away and not only `action` mail.
- When the server is down, autodo catches up on the next check.
- Mail that was moved before this change stays where it is.

## Constitution check
- P3: no new effect. The same two reversible tools (`mail.mark_read`, `mail.move`), later and less often.
- P16: each move is in the action log with its actor and can be undone.
- No new outbound host and no LLM egress. No constitution change.

## Scenario IDs
- Added: MTR-012.b, MTR-013.b, MTR-063.a, MTR-064.a, MTR-064.b.
- Modified: MTR-006.b, MTR-021.c, MTR-023.a, MTR-028.a, MBX-004.b, MBX-005.a, MBX-009.a.
- Removed: none.
