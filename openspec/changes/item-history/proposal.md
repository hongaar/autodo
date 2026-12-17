# Item history: what happened to a mail, paper, todo, event or payment

## Why
A user can see what autodo did across the board on the receipt, but not the story of one item: how it came in,
what autodo decided about it and why, what a user did, and what autodo then did on its own because it learned from
earlier choices (#450).

## What changes
- A read API gives an item's history, newest first, built from what autodo already keeps: the item, its triage,
  the items made from it or it was made from, the action log (ACT-001) and the audit events about it (USR-006).
  No new log. The server sends codes and facts; the app writes the sentences (USR-009).
- A step is marked learned only when that can be shown: the triage request carried the user's own corrections for
  the same sender (TUN-004, TUN-005).
- A step that is an action autodo can undo offers Put it back on its own, as the receipt does (ACT-011, ACT-012).
- Every side sheet (mail, paper, todo, event, payment) ends with a "What happened" section, folded to the newest
  step.

## Scenario IDs
- ADDED ACT-015.a A mail's story, ACT-016.a Learned from your corrections, ACT-017.a Put back and back again
- ADDED ACT-018.a What happened on a sheet

## Constitution
Touches P16 (accountable autonomy: every action logged with its reason and undoable) and P11 (actions attributed
to a user or autodo); it only shows what is already recorded. No new outbound host, no LLM egress, no money moved,
no new stored data.
