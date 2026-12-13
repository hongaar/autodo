# Prototype source

The clickable prototype lives on the Claude canvas "autodo redesign". These files generate its Today boards,
so the phone and wide versions share one logic class and one set of markup pieces.

- `logic.js`: the sample data and behaviour (states, cards, done, later, undo, animations' timing).
- `receipt.js`: the same for the receipt (lines, put back, kind tabs).
- `mail.js`: the same for Mail (folders, a mail opened, read it and put it away, undo).
- `papers.js`: the same for Papers (folders, years, a paper opened, adding one).
- `money.js`: the same for Money (the sentences, accounts, in and out, a payment opened).
- `find.js`: the same for Find or ask (matches while typing, a result opened in place, three canned answers,
  asked before). On every
  other board the find field is a link to this board; `page()` in `gen.py` makes that swap.
- `office.js`: the same for the Back office (the sections, the trust setting, the level per kind of action).
- `settings.js`: the same for Settings (one list of settings behind the short list, the table and the text).
- `firstrun.js`: the same for the first run (hello, four questions, the first report).
- `gen.py`: the markup for both boards. `python3 gen.py <folder>` writes `Today.dc.html` and
  `TodayWide.dc.html` into `<folder>`; publish those two files to the canvas under `project/`.

Before regenerating, read the boards from the canvas and compare: the owner edits them by hand there (for
example the default of the `situation` tweak). Carry such edits into these files first.

Synthetic data only (constitution P2).

This is one of four copies of the design that are kept in sync: the code, the component page (`/gallery`), the
guidelines, and the canvas made from these files. See "Four copies of one design" in `docs/ui.md`.

## Check a board before publishing
Render it with the canvas's own runtime, not a stand-in: a stand-in hid a bug where `this.state` starts as
`{}` rather than empty, so defaults must be merged in (`{ ...defaults, ...this.state }`).

1. Read `artifact-type/dc-runtime.js` from the artifact (`read_file` with `paths`) and save it as `support.js`
   next to the generated boards.
2. Serve that folder: `python3 -m http.server 8765`.
3. `node preview/shot.js <Board.dc.html> <out.png> <width> <height> ["<playwright steps using p>"]`.

A board the owner saved from the canvas comes back with normalised markup (`&amp;`, `</path>`). Publishing a
regenerated copy over it is refused; make the change on the live copy instead.

The site boards (section 11 of `../screens.md`) come from `site.py` and `site.js`: `python3 site.py <out dir>`
writes `SiteHome`, `SiteHomePhone`, `SiteInstall`, `SiteChangelog` and `Site404`. Its
`stable` tweak shows the home page before the first stable release. It reads the shared head from `gen.py`.
