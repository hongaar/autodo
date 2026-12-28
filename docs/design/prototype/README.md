# Prototype source

The clickable prototype lives on the Claude canvas "autodo design", page Prototype. These files generate
its boards, so the phone and wide versions of a screen share one logic class and one set of markup pieces.

One board per screen. Its states (an opened card, an empty screen, a sheet) share that board: each board has a
**View** tweak that picks the state it opens in, and the board stays clickable from there. The Back office has a
board per section (wide), and Log in, Setup, Recovery and the certificate page have boards of their own. The
kit (the component page at `/gallery`) is a board too.

- `logic.js`: the sample data and behaviour (states, cards, done, later, undo, animations' timing).
- `receipt.js`: the same for the receipt (lines, put back, kind tabs).
- `step.js`: a step of How to do it with its buttons (Today, Mail, Papers).
- `ask.js`: the question on Today about an item, on top of its side sheet (Mail, Papers, Calendar).
- `top.js`: a phone screen's top row (find field, areas, your menu), which leaves with the page and comes back on scrolling up.
- `mail.js`: the same for Mail (folders, a mail opened, read it and put it away, undo).
- `papers.js`: the same for Papers (folders, years, a paper opened, adding one).
- `money.js`: the same for Money (the sentences, accounts, in and out, a payment opened).
- `find.js`: the same for Find or ask (matches while typing, a result opened in place, canned answers that
  play their steps and thinking, Stop, asking on, asked before). On every
  other board the find field is a link to this board; `page()` in `gen.py` makes that swap.
- `office.js`: the same for the Back office (the sections, the trust setting, the level per kind of action).
- `settings.js`: the same for Settings (one list of every setting, as the table and as text).
- `firstrun.js`: the same for the first run (hello, four questions, the first report).
- `entry.js`: the same for the screens before the app (Log in, Setup, Recovery, the certificate page).
- `gen.py`: the markup. Each `board(name, title, group, …, views)` call registers one board with its View
  states. `python3 gen.py <folder>` writes every `<name>.dc.html` and `proto-layout.json` into `<folder>`:
  the boards' places on the canvas, one row per group with a title above it. Publish the boards under
  `project/`, and merge `proto-layout.json` into `project/canvas.json` with page `proto`, keeping the other
  pages' boards and notes.

The moves between screens (guidelines §4 Motion) are not on the canvas: each screen is a board of its own. The app
itself and `/gallery` show them.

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
writes `SiteHome`, `SiteHomePhone`, `SiteChangelog` and `Site404`. Its
`stable` tweak shows the home page before the first stable release. It reads the shared head from `gen.py`.
