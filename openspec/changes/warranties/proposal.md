# Warranties and receipts (#15)

## Why
A receipt is only worth keeping for the moment something breaks, and by then nobody knows where it is or whether the
warranty still runs. autodo already files receipts and knows people and things (ADR 0011), but it never connects
the two.

## What changes
- **A purchase that lasts becomes a thing** (WRT-002, WRT-005, WRT-006). When an invoice or receipt for a durable good of € 50 or more
  is filed, autodo finds or makes the thing ("Bosch dishwasher") in What I know, links the receipt `about` it as the
  proof of purchase, and stores the day it was bought and the day the warranty ends: the date the paper states, or
  two years by law. Logged with its reason, undoable. A filed manual for the same thing joins it.
- **Two well-known keys** (WRT-001): `warranty.bought_on` and `warranty.until`, without a deadline rule: no card on
  Today (owner's decision).
- **The extraction** (ARC-032) also returns, in the same call, the thing a paper is about when it is a durable good
  (name and kind) and a stated warranty end date. A new paper kind `manual` (ARC-001).
- **Looking it up** (WRT-003, WRT-004): an opened receipt says how long its warranty runs; the thing's row in What I
  know says "Under warranty until …" or "Warranty ended on …"; the chat reads the dates, so Find answers "is the
  dishwasher still under warranty?". No Under warranty list on Papers (owner's decision).
- **By hand** (CFG-042, CFG-043): the thing's Change sheet gets a Warranty part, with Change or Add one; an empty end
  date means two years by law.

New capability `documents/warranties`, prefix WRT, added to docs/capabilities.md.

## Constitution check
- P2/P5: no new outbound host and no new LLM egress. The two new answer fields ride on the existing
  `document.extract_fields` request, whose input is unchanged; the name finder and redaction still apply. Warranty
  dates are not sensitive.
- P10: the € 50 floor is compared in integer minor units of `EUR`.
- P11: no behaviour depends on a subject kind's name; any person or thing can hold a warranty.
- P13/P16: `warranty.track` is an internal action in the action log, with its reason and an inverse.
- P3: nothing is bought, claimed or sent.

## Scenario IDs
- Added: WRT-001.a–b, WRT-002.a–c, WRT-003.a, WRT-004.a, WRT-005.a–b, WRT-006.a, ARC-032.a, CFG-042.a–b, CFG-043.a–b.
- Modified: ARC-001 (the `manual` type).
- Removed: none.
