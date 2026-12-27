# Clearer payment and subscription sheets

## Why
A subscription found in payments carries the bank's name for it, which can be a payment service nobody recognises. The
category part of an opened payment takes a lot of room and repeats itself, In short says "No paper needed" on every
household payment, and the category filter is gone while nothing is sorted yet.

## What Changes
- A subscription can be given another name, used everywhere, with the bank's own name kept.
- A payment's category is one button that opens every category as small buttons.
- In short says something about this payment, or is not there. "No paper needed" is no longer shown.
- The category filter is always there, and can show the payments that are not sorted yet.

Scenarios added: SUB-018.a, SUB-018.b, SUB-018.c, LED-022.e, LED-023.d, LED-032.a. Modified: SUB-008, SUB-009, SUB-010.a,
LED-022, LED-023, LED-023.c, LED-024.a. Removed: none.

## Constitution
Touches P3 (Money only looks: the new action is internal), P7 (logged, with Undo) and P9. It violates none. No new outbound
host and no LLM egress.

## Impact
One new column on the subscription table, one internal tool, one endpoint, and the Money screen.
