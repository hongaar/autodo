# Proposal: Papers

## Why

The documents pages list a scope's documents by folder with filters (ARC-005). In the redesign Papers is the
shelf of every document, filed: add one and see where it went, browse folders by year, see what came in, and
open a paper with what autodo read in it and why it put it there (#200, `docs/redesign/screens.md` §5). Lane:
quick (inside `documents/archive`), proposed here for the owner's batch review of wave 0.

## What Changes

- Folder tiles across areas: same-named folders of different areas are one tile in All areas.
- A year switch (this year, last year, older, or all), by the paper's date.
- Just in: the newest papers of the last 7 days.
- Add a paper through the file inbox, with its state shown under the button.
- A paper opened: the file, what was read in it (correctable), what it is linked to, and where it was put and
  why.
- The Papers screen in the new frontend (`frontend/src/screens/papers/`), with the find field scoped to
  papers. The old documents pages are frozen and keep ARC-005 until #205.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `documents/archive`: ADDED ARC-017 to ARC-022.

## Scenario IDs

| ID | State |
|---|---|
| ARC-017.a, ARC-017.b | new |
| ARC-018.a | new |
| ARC-019.a | new |
| ARC-020.a, ARC-020.b | new |
| ARC-021.a | new |
| ARC-022.a | new |

## Constitution check

- **P2, P8:** a paper's file is served only to the logged-in user, from the encrypted object store
  (ING-009); nothing is written outside the instance.
- **P5:** adding a paper uses the inbox and filing as they are (INB, ARC-002, ARC-003); no new workload, no
  new egress.
- **P11:** each paper keeps exactly one scope; merging tiles across areas is a view, not a move.
- **P16:** corrections are recorded as today (ARC-005).

No new outbound host. No principle is violated.
