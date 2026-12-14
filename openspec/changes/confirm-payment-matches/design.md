## Context

`reconciliation.py` already confirms (through `subjects.confirm`), dismisses (the `reconciliation.dismiss`
tool, undoable) and links by hand (REC-009). Money's read model (`money.py`) lists rows and opens a payment; it
shows a proposed pays link only as Today's generic "belongs with" card.

## Decisions

- **Endpoints on the Money API**, not on Today's: `POST /money/matches/{link}/confirm`,
  `POST /money/matches/{link}/dismiss`, `POST /money/payments/{payment}/papers` with a paper id, and
  `DELETE` on the same press for Undo where it has one (`POST /money/matches/{link}/undo`). They call the
  reconciliation service only. LED-021 is retired in favour of LED-024, which keeps the promise that matters:
  no Money call reaches a bank or an account, and the screen says autodo cannot pay or move money.
- **Undo** of Confirm puts the link back to `proposed`; of Not this undoes the `reconciliation.dismiss` action;
  of a hand link removes the link.
- **Rows carry `maybe`**: the proposed papers of a payment (link id, title, date, amount, area). The row shows
  the buttons only when there is exactly one.
- **The picker** comes with an opened payment that has no confirmed paper: up to 20 candidates from
  `paid_by().choices`, ordered same amount first, then by distance in days from the booking date; the name
  filter runs on the server so it reaches papers past the first 20.
- **Today**: a card about a pays link answers No through `reconciliation.dismiss`, so both places agree.

## Ports and adapters

No new port. The web adapter calls the reconciliation service; core stays free of integration code. No data
leaves the machine.

## Risks

A wrong Confirm can be undone right away; later unlinking is out of scope (a follow-up if wanted).
