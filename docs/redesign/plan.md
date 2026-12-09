# autodo redesign: plan

How the redesign gets from approved guidelines to a changed app. The design itself is in
[guidelines.md](guidelines.md); read that first. Tracking issue: #177.

## Where things are
| Thing | Where | State |
|---|---|---|
| Guidelines | `docs/redesign/guidelines.md` | Approved 2026-12-09 |
| Prototype | Claude canvas "autodo redesign" (private to the owner), page **Prototype** | Every screen built and approved 2026-12-09 |
| The screens, written out | `docs/redesign/screens.md`, pictures in `docs/redesign/screens/` | Done. Spec authors read this, not the canvas |
| Backlog | Issues #195 to #204, one per slice, in the Backlog ranking | Done 2026-12-09. Absorbed issues closed as duplicates (see #177) |
| Frontend split | `docs/adr/0018-dedicated-frontend.md` | Decided 2026-12-09: a React app on a JSON API, a rewrite switched on once. #195 is the foundation, #205 the switch-over |
| Explored directions, brand sheet | Same canvas, page **Directions and brand** | Kept for reference. Board D is the chosen one |

## Phase 1: the prototype
One screen at a time. Each screen is shown to the owner and changed until they say it is right, then the next
one starts. Do not build ahead: a later screen often changes because of feedback on an earlier one.

### How a screen is built
- One artboard per screen on the **Prototype** page of the canvas, 390×844, `"is_interactive": true`,
  `"page": "proto"`, 80px apart in a row. Follow the canvas type's own instructions for the file format.
- The Today boards are generated from `docs/redesign/prototype/` (see its README). Build new screens the
  same way when they have a phone and a wide version.
- Copy the shell from `Today.dc.html`: the colour values come from `renderVals()` (`paper`, `sheet`, `ink`,
  `stamp`, `bar`, `barText`) so the area filter and the `nightShift` tweak work everywhere. Keep the bottom
  bar and the area switch identical on every daily screen.
- Screens link to each other with plain `<a href="Other.dc.html">`.
- State that must survive between screens does not exist in this format. Each screen starts from its own
  realistic sample data. That is fine for a prototype.
- Synthetic data only, the same cast everywhere: Alex; areas Household and Business; De Kleine Beer
  (daycare), Bakker Dakwerken, Studio Vos, Tandartspraktijk Linde, Garage Smit, Eneco; today is Wed 9 Dec 2026.
- Every screen gets a wide version right after its phone version is approved: a second artboard (1280 wide,
  `"expand": "fill"`), placed to the right of it. Copy the rail and two-column shell from
  `TodayWide.dc.html`. Give every interaction its motion (guidelines, Motion).
- After each approved screen: update the checklist on #177. If feedback changes a rule, change
  `guidelines.md` in the same commit, so the guidelines stay true.

### Screens, in order
| # | Screen | What it must show and let you do |
|---|---|---|
| 1 | **Today** (built) | Five states through the `situation` tweak; the area switch recolours the paper and filters cards; a card opens a sheet; done, answered and "Tomorrow" leave a stamped line with Undo; "and 2 more" |
| 2 | **A card, opened** (built, inside the Today artboard so done and undo carry back) | Simple cards finish on the card and have "How" (bottom sheet); detailed ones have an arrow button (full screen). Wide: a side sheet. Where to do it with steps, a go-there button or copyable details; where it came from; what was read; "This isn't for me"; done and Tomorrow in the bar |
| 3 | **The receipt** (built, phone and wide) | Opened from Put away. Grouped by day, one sentence per line, "Put it back" on each, lines that cannot be undone say so. Filter by Mail, Papers, Money |
| 4 | **Mail** (built, phone and wide, waiting for review) | The find-or-ask field is scoped to mail ("Find in mail, or ask"), not a second search box. Folder tabs: Needs you, For reading, Put away. Rows are sender, one-line summary, date. A mail opened shows autodo's summary first, then the mail, then where it was filed and why. No compose, no send |
| 5 | **Papers** (built, phone and wide, waiting for review) | The find-or-ask field scoped to papers, "Add a paper" with its result right below it, then folders by kind with a year switch, then "Just in". A folder shows its subfolders as outlined tiles and keeps the year switch; pressing the chosen year again shows all years. A paper opened shows the picture or PDF, the facts read from it (amount, date, who), and what it is linked to. A drop zone to add one |
| 6 | **Money** (built, phone and wide, waiting for review) | Sentences first: what is left to pay this month, what is owed to you, VAT set aside and when it is due, net worth with its change. Then accounts, then transactions. A transaction opened shows the matched invoice or receipt. Business-only parts (VAT) show only when a business area exists |
| 7 | **Find or ask** (built, phone and wide, waiting for review) | Focusing the field opens a full screen. Typing shows matches grouped by Mail, Papers, Money, People and things. A question gets an answer in prose with the sources as links. Earlier questions are listed below. A result opens in place (side sheet on desktop, full screen with "‹ Results" on the phone) with the short version and "Open in Mail / Papers / Money" |
| 8 | **Back office** (built, phone and wide, waiting for review) | Plain `sheet` background. Seven sections from the guidelines as a list with one state line each. Build "What I may do" in full: the trust dial, then kinds of action grouped by Mail, Papers, Money, each with its level in words; irreversible ones locked to "Always asks". Built as: three positions for the dial (I always ask first, I act when I am sure, I act whenever I can), two levels per kind (I ask first; I do it, then tell you), a kind set by hand is marked and can be reset, paying is locked to "I never do this". All sections are drawn. What I did: every action with its reason, filters by place and by "on my own / after asking", put back per line. What I know: people and things, rules, facts, each with its source and "Forget this", and a field to tell autodo something. Connections: mailboxes, bank, AI models, papers and backups, each with a state word and one action where needed. Privacy: cost this month, masking, what was sent last (shown masked), what never leaves, copy and delete. This computer: name, address, certificate, version, health, restart (asks first) |
| 9 | **Settings, easy view** (built, phone and wide, waiting for review; one board with screen 10) | Thirteen sentences with the control inside the sentence, under You, Areas, Trust, Today, Look and Cost; a link to All settings. A choice shows all its options as pills, so nothing is hidden in a menu |
| 10 | **Settings, full view** (built, phone and wide, waiting for review) | Search, table of every setting, changed mark, "changed only" filter, reset per row, right control per type, a refusal shown next to a wrong value. "Edit as text" with a line marked wrong and the reason; Save is disabled until it is valid. Built as: 24 synthetic settings; the text is `key = value` lines with `#` comments, not JSON; a left-out line keeps its value |
| 11 | **First run** (built, phone and wide, waiting for review) | Name and language, connect a mailbox, a backup (sign in at Google Drive, Dropbox or Proton Drive), where papers are kept (the same online storage as the backup, or a folder on this computer; no advice about backing that folder up), choose the trust level, first report. Four or five steps, one question per screen, the look at full strength. Built as: a hello screen, five questions, then the first report read out line by line and ending in the weather word. The mailbox can be skipped ("Not now"), and then the first report is "Foggy". "I act when I am sure" is picked to start with |
| 12 | **Today, wide** (built) | Left rail, find-or-ask on top, report left, outlook and put away right; an opened card takes the right pane |

### Open questions to settle while prototyping
Ask each one when its screen comes up, not before.
- Areas: decided 2026-12-09. The small "All areas" switch on every screen, and a strong colour edge on each
  Today card in All areas (pink `#FF6F91`, green `#2FC27D`, blue `#4A9DFF`). The chips are gone and so are the
  two alternative boards.
- Starting trust level: decided 2026-12-09. "I act when I am sure", in First run, Settings and the Back office.
- Backup in First run: decided 2026-12-09. It can be skipped ("Not now").
- Settings as text: decided 2026-12-09. `key = value` lines, not JSON.
- Where do People and things live for daily use: only through Find, or a fourth shelf? (screen 7) Built as: only through Find, as the first group in the results, each with "What I know" unfolding in place. Owner to confirm.
- Does Mail show noise at all, or only a count? (screen 4) Built as: only a count, as one sentence at the end of Put away that links to the receipt. Owner to confirm.
- Net worth on Money by default, or behind a tab? (screen 6) Built as: by default, as the last sentence, with the accounts behind "How so?". Owner to confirm.
- What exactly are the dozen easy settings? (screen 9) Built as: name, language, paper per area, Business on or off, the trust level, how long things can be put back, what "soon" means, when "Tomorrow" comes back, night shift, text size, motion, the monthly AI limit. Owner to confirm.
- Dutch: the prototype is English. Check the Dutch weather words with the owner before the spec work.

## Phase 2: backlog
When the prototype is approved as a whole:
1. Write `docs/redesign/screens.md`: one short section per approved screen with a screenshot name, the rules
   that came out of feedback, and the existing pages it replaces. This is what spec authors read; they cannot
   open the canvas.
2. Rework the backlog through issues (CLAUDE.md, "Work items live in GitHub issues"). One issue per slice
   below, each `Part of #177`. For every existing issue listed under "Absorbs or answers" on #177, either fold
   it into a slice and close it as Duplicate of that slice, or leave it and say why.
3. Put the slices in the Backlog ranking in the order below. The owner moves them to Todo.

### Slices, in build order
The UI is rewritten as a dedicated frontend ([ADR 0018](../adr/0018-dedicated-frontend.md)): React, TypeScript
and Vite in `frontend/`, built to static files that the Python app serves, on a JSON API under `/api`. It is
a rewrite that is switched on once:
- The old UI is frozen (fixes only) and stays the app's UI until the last slice. Nobody spends effort on
  making old pages fit the new shell.
- Every slice builds its screens in the new frontend together with the API they need and lands on the
  integration branch `redesign`, where the new frontend has its own address, off by default. One PR brings
  `redesign` to `main` at the end.
- **The slices are not built one after another.** [push.md](push.md) says how they run in waves, what is
  relaxed in between and what the end must pass. Read it before starting a slice.
- Each slice is its own OpenSpec change. It adds requirements for the new screen and its API. Requirements
  that describe the old UI stay until the switch-over slice removes or renames them, so the specs are true
  at every commit.
- Behaviour that lives in the backend (new autonomy defaults, the settings store) changes for the old UI
  too, as soon as its slice merges.

| # | Issue | Slice | Lane | Main specs touched |
|---|---|---|---|---|
| 1 | #195 | **Frontend foundation and the look**: `frontend/`, the build in the gate and the image, API conventions (session, CSRF, errors), tokens, bundled fonts, sheets, marks, both themes, a first empty screen behind the login | Full (new stack, ADR 0018) | `platform/web-ui`, a new capability for the API if it needs one (register it in `docs/capabilities.md`) |
| 2 | #196 | **The voice**: tone rules, first person, glossary; rewrite the tone part of `docs/ui.md`; the text catalogue of the frontend in both languages | Quick | `platform/web-ui`, `platform/language` |
| 3 | #197 | **Shell and navigation**: bottom bar or rail, four places and Find, the area switch with paper stocks and coloured edges, avatar menu | Full | `platform/web-ui`, `assistant/scopes` |
| 4 | #198 | **Today**: state headline from counts, cards with one next step and Later, a card opened, outlook and put-away paragraphs, fog | Full (rewrites BRF-001 to BRF-005) | `assistant/briefing`, `tasks/todos`, `tasks/deadlines`, `platform/system-health` |
| 5 | #199 | **Do it, tell me after**: new defaults for reversible actions, proposals as questions, the receipt as the one timeline | Full (autonomy, effects) | `assistant/tools-and-autonomy`, `assistant/action-log` |
| 6 | #200 | **Shelves**: Mail, Papers, Money | Quick each, three changes | `mail/triage`, `documents/archive`, `ledger/*`, `accounting/*`, `finance/*` |
| 7 | #201 | **Find or ask** | Full (merges search, quick jump and chat) | `assistant/search`, `assistant/chat`, `platform/web-ui` |
| 8 | #202 | **Back office**: the seven sections | Quick | `platform/web-ui`, `platform/settings-ui` |
| 9 | #203 | **Settings store and two views** | Full (new store, text editor) | `platform/settings-ui`, new capability if the store needs one |
| 10 | #204 | **First run** | Quick | `platform/settings-ui` (CFG-001) |
| 11 | #205 | **Switch over**: the new frontend becomes the UI; the old templates, page routes, styles, daisyUI and their tests are deleted; old UI requirements removed or renamed (UIX-001, UIX-002, UIX-011, UIX-014, UIX-015 and the page requirements) | Full (removes requirements) | `platform/web-ui` and every spec with page requirements |

Slices 1 and 3 are built together as the base. Slice 2 runs beside it. Slices 4 to 10 run at the same
time once the base is there ([push.md](push.md)).

## Phase 3: build
Per slice: `/spec` (full lane stops for approval, in one batch, see [push.md](push.md)), tests, the push
checks, PR into `redesign`. The full gate and archiving come in the hardening wave. UI tests find
elements by `data-*`, role and text. Tests of the old UI stay as they are until the switch-over slice
deletes them with the pages; each slice brings the tests of its new screen.

## Guardrails for whoever continues
- The constitution still wins. The redesign changes how autodo talks about its work, not what it may do:
  nothing sends, pays or deletes on its own, and irreversible effects keep asking per action (P3, P16).
- No real data in the prototype, the docs or the issues (P2).
- Fonts are bundled, not loaded from the internet, in the app (P1, P14). The canvas may load them from
  Google Fonts; the app may not.
- Do not let machine words back onto the daily screens. If a screen needs the word "proposal", "model" or
  "autonomy" to make sense, the design is wrong, not the vocabulary.
