# Prototype source

The clickable prototype lives on the Claude canvas "autodo redesign". These files generate its Today boards,
so the phone and wide versions share one logic class and one set of markup pieces.

- `logic.js`: the sample data and behaviour (states, cards, done, later, undo, animations' timing).
- `receipt.js`: the same for the receipt (lines, put back, kind tabs).
- `gen.py`: the markup for both boards. `python3 gen.py <folder>` writes `Today.dc.html` and
  `TodayWide.dc.html` into `<folder>`; publish those two files to the canvas under `project/`.

Before regenerating, read the boards from the canvas and compare: the owner edits them by hand there (for
example the default of the `situation` tweak). Carry such edits into these files first.

Synthetic data only (constitution P2).
