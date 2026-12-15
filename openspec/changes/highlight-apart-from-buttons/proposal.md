# Highlight apart from buttons

## Why
The highlighter and the buttons that act shared one yellow, so a highlighted phrase looked pressable. As a full
block the highlight covered the line above it on a two-line headline, it vanished on butter paper, and at night a
bright yellow block on deep ink was too loud.

## What changes
- A new token `act` (`#4FD98C`, green) for buttons that act right away; they keep ink words (deep ink at night).
  Ink buttons that open something stay as they are.
- The highlighter is a marker stroke over the lower part of the words, so it never reaches into the line above.
  On butter paper it is pink (`#FFB8C8`). At night it is a periwinkle stroke (`#3B45C4`) with yellow words.
- Same look on autodo.now: green buttons, the marker stroke and the night colours.
- UIX-023 lists the `act` token; UIX-024 says green acts; new scenario UIX-024.c.

## Constitution check
Looks only. No data, privacy, effects or egress change.

## Scenarios
- UIX-024.c (new): a highlight never looks like a button.
