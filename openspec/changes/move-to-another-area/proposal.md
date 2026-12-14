# Move a mail or paper to another area

## Why
An item put in the wrong area can only be corrected for memory facts, rules and subjects today. A paper can be
moved between folders of its own area (ARC-025), and an opened mail cannot be moved at all. The owner wants to
move any mail or paper to another area from its opened side panel (#322). The Inbox folder Check (#255) needs
the same move for its "No, <area>" answer.

## What changes
- **Papers**: the Papers API moves a paper to another area too. Without a folder it keeps its folder path in the
  new area, made there when missing. The Move sheet shows the areas as a choice on top when there is more than
  one; picking another area shows that area's folders.
- **Mail**: the Mail API moves a mail to another area, undoable. Its pending mailbox proposals are replaced by
  the new area's, under the new area's autonomy; actions already applied stay (as when correcting a category,
  MTR-008). An opened mail offers `Move to another area`.
- **What goes along** (new SCP-016): the open todos that follow up only the moved item, and for a mail the papers
  filed from its attachments, move with it. Undo moves them all back.
- A move is a correction: audited, and an episode `corrected` in the new area when the assistant had placed it
  (existing SCP-006).

## Owner decisions (project thread, 2026-12-14)
Papers filed from a mail and open todos move along; only pending mailbox proposals switch, applied labels stay.

## Constitution check
- P11 Areas are data: every item still belongs to exactly one area; nothing depends on an area's name.
- P2 Privacy: an instance has no per-area members, so a move changes no one's access. It changes which area's
  context the assistant uses for the item, and where the paper copy sits (ARC-014, unchanged rule).
- P3/P7 External effects: mailbox actions are only requested through the existing tools, under the new area's
  autonomy, and logged; nothing irreversible is added. No new outbound host, no new LLM egress.
- Accountable autonomy: every move is audited and undoable.
Violates none.

## Scenario IDs
All added; none changed or removed. ARC-026 is left free for the Inbox folder change (#255).

| Requirement | Scenarios |
|---|---|
| SCP-016 What goes along with a move | SCP-016.a, SCP-016.b |
| ARC-027 Moving a paper to another area | ARC-027.a, ARC-027.b |
| MTR-028 Moving a mail to another area | MTR-028.a |
| MTR-029 Move to another area, from the opened mail | MTR-029.a |
