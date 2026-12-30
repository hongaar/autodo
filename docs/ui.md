# Web UI guide

How autodo's screens look, talk and are built. The app is a React app in `frontend/` ([ADR
0018](adr/0018-dedicated-frontend.md)); the requirements are in
[`openspec/specs/platform/web-ui/spec.md`](../openspec/specs/platform/web-ui/spec.md) (UIX) and
[`openspec/specs/platform/language/spec.md`](../openspec/specs/platform/language/spec.md) (LNG).

## Who we write for
Someone who runs a household or a small business and is not technical. They should be able to use every screen
without knowing what a model, a workload or a redaction profile is.

## Voice
autodo speaks as "I", to "you", in short plain sentences: a calm, slightly dry person who is good at paperwork
and does not make a fuss about it. The design behind it is in [the design guidelines](design/guidelines.md),
section 3; the requirements are LNG-008 to LNG-010.

- **One voice everywhere**, also in settings, choices and pills. autodo is always "I" and the person is always
  "you": "I always ask first", "I call you Alex", "How much I do on my own". Never "me" or "my" for the person
  ("Ask me first", "Call me Alex"), and never autodo in the third person ("Asks first", "The assistant filed it").
- **The person's own words** are the one exception: a button that is their answer speaks for them ("I've signed
  it", "Not needed", "This isn't for me", "Home", "Business"). Their keys start with `reply.`.
- **Say what happened and what comes next.** "I filed 23 mails." "Sign it before Friday." Messages name what
  changed; errors say what to do next, next to the thing they are about.
- **Exact numbers, dates and names.** Never "some", "a few" or "soon".
- **Sentences where something is reported**, labels only for navigation and buttons. Every sentence has a
  capital and a full stop.
- **Buttons say what happens**: "Open the contract", "Put it back". Solid ink acts, an ink edge with an arrow opens. A step back in a
  flow (`Back` in `ui/Button.tsx`) is the pen-drawn chevron with its words underlined, never a `‹` character.
- No exclamation marks, no emoji, no praise for doing your admin, no guilt for not doing it, no blame.
- **No machine words on the daily screens** (Today, Mail, Papers, Money, Find or ask, first run): no proposal,
  autonomy, model, task, scope, workload, redaction or token. The Back office may use the plain labels of the
  glossary below ("AI model"); "scope" is never shown anywhere.

### Weather words
The state headline on Today uses a fixed scale, picked from counts, never by a language model. The words live
in the shared catalogue under these keys and nowhere else.

| Key | When | Text |
|---|---|---|
| `weather.clear` | Nothing needs you, nothing is due within 7 days | All clear. |
| `weather.mostly_clear` | 1 or 2 things need you, none due today or tomorrow | Mostly clear. |
| `weather.cloudy` | 3 or more things need you, or one is due tomorrow | Clouding over. |
| `weather.rain` | Something is due today or is overdue | Rain today. |
| `weather.fog` | I can't see or can't work: mailbox, storage, backup or AI | Foggy. |

Fog wins when both apply, and the sentence under it names the other state too. The weather is only in the
headline and in the name of "The outlook": no weather icons, no storm, thunder or umbrella, and the sentence
under the headline is literal ("Two small things today, then you're free.").

### Where the quirk goes
A little oddness is allowed in the state headline, empty states, the moment something is done and the first-run
screens: "That was the last one. Go outside." "Nothing by that name. I looked everywhere I'm allowed to." It is
never in amounts, deadlines, errors, anything that can't be undone, or the security and recovery screens:
"I couldn't reach your mailbox since 08:14. Check the password."

## Glossary
What things are called on screen, for the frontend in `frontend/`. Internal names stay in the code and in
Technical details.

| Internal | On screen |
|---|---|
| scope | Area; "All areas" when none is picked |
| proposal that can be undone | Done, and a line under Put away with Put it back |
| proposal that needs the person | A question on Today, its answers as buttons ("Home", "Business") |
| todo, deadline | A todo on Today: a thing to do, with when and where |
| snooze | Later, which gives Tomorrow, In three days and Next week |
| dismiss | Not needed, beside the done button of an opened todo; This isn't for me on a card that asks; on a todo from a mail, Don't make todos like this |
| tuning | Improve this |
| undo | Undo right after; Put it back under Put away |
| action log | Put away |
| audit log | Logbook (Back office) |
| trust setting | How much I do on my own: I always ask first / I act when I am sure / I act whenever I can |
| level of one kind of action | I ask first / I do it, then tell you; By hand when set apart from the dial |
| irreversible effect | I always ask, with the reason |
| moving money | I never do this |
| memory, facts, rules, subjects | What I know; People and things |
| egress, workloads, cost, recorder | Privacy |
| connections | Connections |
| LLM provider connection | AI service |
| `ai.model` | The model I use (one row in Connections, Choose another model) |
| embedding model, semantic search | Searching by meaning |
| entity redaction, `ai.hide_names` | Hiding names and numbers |
| health problem | A Foggy card on Today with one fix |
| instance, TLS, system status | This installation; Security certificate; How it is running |
| user's profile, `you.name`, profile picture | Your profile; Your name; Your picture |
| WebAuthn credential, passkey slot | Passkey ("Log in with a passkey", "Add a passkey on this device") |
| documents, archive | Papers |
| ledger, transactions, VAT, net worth | Money |
| search, quick jump, chat | Find or ask |
| dark theme | Night shift |

## Languages
The frontend's texts live in flat JSON catalogues, `texts/en.json` and `texts/nl.json`, one pair per folder:
`frontend/src/texts/` for the words every screen shares (places, the area switch, the menu, card actions,
stamps, section names, trust levels, weather words, errors) and `frontend/src/screens/<name>/texts/` for each
screen. A key maps to a string with `{name}` placeholders; a count has `key.one` and `key.other`. Use a shared
key before adding a screen key. Both files of a pair hold the same keys, with the same placeholders. `uv run
python -m tools.voice` checks every catalogue against the voice above, in both languages (LNG-008 to
LNG-010), and refuses a key a screen passes to `t()` that no catalogue has (LNG-002); the folders
`screens/office` and `screens/settings` are the Back office. A setting's name and help are
`setting.<key>.name` and `.help` in the Settings catalogue.

Dates, numbers and amounts are written by the frontend for the page's language: `8 december 2026`, `14:05`,
`€ 1.234,56`. The backend sends data and stable codes (a stamp's code, a fact's `word`, a refusal's `code`),
never sentences, except text autodo writes itself (a card's explanation, an answer); such text carries
`data-autodo-wrote`. The language is the instance's (`region.language`); before setting up, the browser's.

### Dutch tone
- Informal *je* and *jouw*, never *u*. Short sentences, as in English.
- Sentence case in headings and buttons (*Nieuw gebied*, not *Nieuw Gebied*).
- Buttons are verbs in the infinitive: *Opslaan*, *Verwijderen*, *Goedkeuren*, *Afwijzen*, *Ongedaan maken*.
- Keep product and service names as they are: autodo, Google Drive, Proton Drive, Ollama, LM Studio, OpenAI.
- Keep English loanwords Dutch people use for these things: *e-mail*, *mailbox*, *chat*, *cloud*, *app*.

### Dutch glossary
One thing has one word, in each language: the table names it, and `tools.voice` refuses the other words that were
in use for it (LNG-014). A receipt (*bon*) is only ever the paper from a shop.

| English on screen | Dutch on screen |
|---|---|
| Home | Overzicht |
| Waiting for you | Wacht op jou |
| Your things | Jouw zaken |
| Mail | Mail |
| Documents | Documenten |
| People and things | Personen en dingen |
| Area / Areas / New area | Gebied / Gebieden / Nieuw gebied |
| Description (of an area) | Beschrijving |
| Feature / Features | Functie / Functies |
| Assistant | Assistent |
| Settings | Instellingen |
| Search | Zoeken |
| System status | Systeemstatus |
| All good / Needs attention / Problem | Alles in orde / Aandacht nodig / Probleem |
| Your account | Je account |
| Who can log in | Wie kan inloggen |
| Log in / Log out | Inloggen / Uitloggen |
| Passkey / Passkeys | Toegangssleutel / Toegangssleutels |
| This installation / Your profile | Deze installatie / Je profiel |
| Password / Recovery key / Recovery sheet | Wachtwoord / Herstelsleutel / Herstelblad |
| AI model / AI models | AI-model / AI-modellen |
| AI task | AI-taak |
| Speed and cost | Snelheid en kosten |
| Runs on this computer / Fast and cheap / Most capable | Draait op deze computer / Snel en goedkoop / Meest capabel |
| Privacy and cost | Privacy en kosten |
| Hide account and ID numbers | Rekening- en ID-nummers verbergen |
| Hide numbers, names, addresses and amounts | Nummers, namen, adressen en bedragen verbergen |
| What it knows | Wat hij weet |
| Kinds of facts and links | Soorten feiten en koppelingen |
| Fact / Rule / Preference | Feit / Regel / Voorkeur |
| What the assistant may do | Wat de assistent mag doen |
| Logbook | Logboek |
| Every kind of action | Alle soorten acties |
| How it earns trust | Hoe hij vertrouwen verdient |
| Never / Ask me first / Do it, I can undo / Just do it | Nooit / Eerst vragen / Doe het, ik kan het terugdraaien / Doe het gewoon |
| Waiting for you / Done / Out of date (proposals) | Wacht op jou / Gedaan / Verouderd |
| Put away (a mail, a paper; the page) | Opgeborgen, opbergen |
| Todo | Todo |
| Match (a payment and a paper) | Koppelen |
| Connect / Disconnect (a service) | Verbinden / Verbreken |
| Bill / Account | Factuur / Rekening |
| Hidden (names and numbers) | Verborgen |
| Approve / Reject / Undo | Goedkeuren / Afwijzen / Ongedaan maken |
| Can't be undone | Kan niet ongedaan worden |
| Sent to AI services | Verstuurd naar AI-diensten |
| Activity | Activiteit |
| Mailboxes | Mailboxen |
| Backups and recovery / Cloud storage | Back-ups en herstel / Cloudopslag |
| Name and home network | Naam en thuisnetwerk |
| Security certificate | Beveiligingscertificaat |
| Conversation / Conversations | Gesprek / Gesprekken |
| Deadline / Deadlines | Deadline / Deadlines |
| Ledger / Bank transactions | Grootboek / Banktransacties |
| Invoice / Receipt | Factuur / Bon |
| VAT / VAT return | Btw / Btw-aangifte |
| Net worth | Vermogen |
| Exchange rates | Wisselkoersen |
| Technical details | Technische details |
| Explain more | Meer uitleg |
| Advanced | Geavanceerd |
| Filter | Filter |
| Save / Cancel / Continue / Back / Remove / Add | Opslaan / Annuleren / Doorgaan / Terug / Verwijderen / Toevoegen |
| Change / Put it back / Not now | Wijzigen / Terugzetten / Nu niet |
| Saved. | Opgeslagen. |
| Light / Dark / Auto (Match my device) | Licht / Donker / Automatisch (Zoals mijn apparaat) |
| Getting started | Aan de slag |
| Recent activity | Recente activiteit |

## The app
`vite build` writes the app into `backend/autodo/adapters/web/built/`, and the instance serves it at its root with
its JSON API under `/api/`. The entry page carries the language and the user's night shift, so nothing
flashes. The daily screens are Today, Calendar, Mail, Papers, Money and Find or ask; the Back office (`/office`),
Settings (`/settings`) and Your profile (`/profile`) open from your menu, in the plain look.

**Navigation.** Five places: Today, Calendar, Mail, Papers and Money. On a phone they are the bottom
bar: Today and Calendar as words, the others as their icon with the name for screen readers. From 900px wide
they are the blue rail, all as words, and the find field is on top of the page. Your menu (your
picture or initial: right of the find field on a phone, with your name at the foot of the rail) holds Your profile, Back office
and Log out. Areas are a flat list: from a second
area on, the area switch (on a phone the dot that starts the find field) shows the area in view and offers All areas
and each area. The phone's top row leaves on scrolling down and comes back on scrolling up (`app/useAway.ts`). The page's paper takes the
area's stock (mint, sky, butter or lilac; pink for All areas), every list is narrowed to it, and the choice is
remembered. In All areas each card and row has its area's left edge, named for screen readers. Things open in a
full sheet on a phone and a side sheet on a wide screen; Escape closes it and focus returns.

**Live updates.** Each tab keeps one event stream open (`app/live.tsx`, `GET /api/shell/events`). An event names
only the views that went stale; the screen's topic (its place, `settings`, or `office`) comes from the route, and
every `useAnswer` on the screen fetches again quietly when it is named: the answer on show stays, `loading` stays
false, and an open sheet keeps what is typed in it. Load through `useAnswer` and a screen is live with no more work.
`api.ts` also remembers the last answers of this tab, so a page you come back to shows in its first frame and is
fetched again quietly (UIX-035); every change made or announced makes it forget them. `answer.of` holds the `deps`
of the answer on show, for what depends on what is shown and not on what was pressed.

**Design rules.**
1. Colour, type and spacing come from the tokens in `frontend/src/ui/tokens.css` only: ink on paper, the
   highlighter for the one thing that matters, solid ink for a button that acts, the stamp for what can't wait. Night shift turns paper into deep ink.
2. Fraunces for headlines and titles, DM Mono for labels and amounts, both served by the instance.
3. One solid ink (primary) button per sheet. Undo is a done line under the card, not a dialog.
4. Every screen works with the keyboard, and respects reduced motion and "Things move when they change: off"
   (`data-motion="off"`). Waits that change what is on the page go through `after()` in `ui/motion.ts`, so they
   are instant when the page keeps still; timings follow guidelines §4 Motion. Every move is the real thing, live
   from the first frame, and a still picture of what was there (`ui/picture.ts`). The page as a whole moves in
   `app/Moves.tsx` and `ui/moves.css`, and `Opened` grows out of the pressed row in `ui/grow.ts`; a screen does
   nothing for either. A list that changes with a tab, week or section takes `ref={useDeal(position)}`, and a row of
   choices takes `ref={useHop(current)}` for its ink. Large things move by transform and opacity only.
5. No spec IDs or code names on screen.
6. Hover follows the table in guidelines §4 Hover, inside `@media (hover: hover)`, and never moves or resizes
   anything. A look setting takes effect through `relook()` in the shell state, at once (UIX-030).

**Components** live in `frontend/src/ui/` and are shown in every state, on every stock, light and night, at
`/gallery` (axe runs on it). Use them instead of new styles:

| Component | Use |
|---|---|
| `Sheet`, `Card` | The page's sheet; a card or row, with its area's edge in All areas (`edge` gives it outright, for the gallery). A card that is one link or button across the whole card gets a caret on its right on its own. A card that opens and has buttons too gets its title in `Opener`, which reaches over the whole card, and its buttons in an element with `data-over` |
| `Button`, `OpenLink` | Solid ink (does it), solid ink with an arrow (`go`: a step forward in a flow, such as Log in or Next), ink-edged (opens something), quiet (the rest); a link that opens a thing. Built on `Press` |
| `Press` | The button under every button, for one with a look of its own (`Undo`, a card's done words). An `onClick` that waits on the server **returns its work** (`onClick={() => save()}`, never `void save()`): from the press on the button stays pressed in and faded and takes no second press, and after 0.4s the small scribble (`BusyMark`) follows its words, in place of an arrow (UIX-037). Work that ends in a new answer waits for it: `await answer.reload()`. `busy` is for work that did not start on the button itself, such as a form's submit, with `useBusy()`. `FilterRow` takes its `onChange` the same way |
| `Stamp` | A rubber stamp for a state that can't wait (Due, Overdue) |
| `FilterRow`, `Tag` | Pills to narrow a list (arrow keys move, one can be cleared), `look="tabs"` for the folders of a list, which scroll sideways on a phone and fade where they go on; a plain tag |
| `AccountPicker` (Money) | A picker on a heading line: an outlined pill, never a card, opening a menu of choices with their area mark and amount, in groups with a heading each, and with `onAdd` an "Add an account" row last |
| `AccountView` (Money) | One chosen account in short, under the heading line: its amount, what it earned or gained, where the amount comes from, what its payments do not explain (a box with two answers after a week), and its buttons |
| `Choices` (Money) | A choice of a few in a sheet's form: edged pills, the chosen one highlighted. `mark` puts the area's colour square in front, for picking an area |
| `CategoryFilter` (Money) | A round icon button beside a heading, highlighted while it narrows, opening a menu of choices with their amount |
| `Headline`, `Title`, `Label`, `Prose` | Type by role |
| `Opened` | A thing opened: full screen on a phone with Back on the left, side sheet on a wide screen with its meta and title beside the close button; `reading` widens the sheet for a mail or paper. It sets `--card`, the surface a card or box inside it takes: give a box `background: var(--card, var(--sheet))`, never `--sheet` alone, or it disappears in the side sheet |
| `Section`, `InShort`, `Related`, `MailText` (`ui/Side.tsx`) | The parts of a side sheet: a section with its icon and label above its box; autodo's summary on yellow; the rows of related things (a caret inside the app, an outbound arrow outside; `note` is a line under the label; a row with `onOpen` opens its item in place, as the sources under an answer in Find do); a mail's own text in its frame, with `fold` for "Show the whole mail" (guidelines "Side sheets") |
| `SheetFoot`, `FootFold`, `FootAction` (`ui/Side.tsx`) | The end of every side sheet: one tinted block of rows, apart from the sections above it. `FootFold` opens in place and starts closed, `FootAction` does something at once |
| `CategoryPicks` (Money) | Every choice as small pills that wrap, the chosen one highlighted, a dashed one that opens a field for a new one, and the ones that don't count apart under a line. Under the correction that asks for it |
| `Improve`, `Correction`, `Asking`, `Goal` (`ui/Side.tsx`) | "Improve this" in that foot: the ways to put right what autodo did with this one thing. Each `Correction` is an underlined line with a smaller line that says what comes of it. `Asking` is one that was pressed and asks something first: its words stay, what it asks comes under them without a box, with Cancel at the end; `Goal` is a place it can go to, an edged pill |
| `WhatHappened`, `Story` (`screens/history/History.tsx`) | The last row of a side sheet's foot, closed until opened, with fine print in it: an item's story from `GET /api/history/{id}`, newest first, each day a heading and a time the steps share shown once; the frontend writes each step's sentence from its code and facts, naming the folder, label or area, days as days; Put it back and Undo stand after the sentence and act on one action. `where` is a line above the steps for what no step says: Money's sheets, where a payment is (ACT-018, ACT-019) |
| `SheetQuestions`, `SheetCards`, `useSheetCards` (`screens/today/SheetCards.tsx`) | Today cards inside another place's sheet: the question about the item right under In short, then the todos of a mail, a paper or an event. A press goes through Today and leaves a line with Undo; a todo opens in the same sheet with a way back |
| `UpdateNotice` (`screens/today/UpdateNotice.tsx`) | A newer version of autodo, under Today's cards and never one of them: `Update`, `Update tonight` or `Show me how`, and `Not now` (REL-024) |
| `OpenedMail` (`screens/mail/OpenedMail.tsx`) | A mail, opened as a side sheet: over Mail, and over Today from a card's link to its mail (`/?mail=<id>`), so Today stays behind it |
| `HowSteps` (`ui/HowSteps.tsx`) | The numbered steps under How to do it, each with up to two buttons that open a site, copy a value, call, write or open a paper (BRF-026); `came_from` adds the line that says a link leaves the sender's site |
| `Icon` | One icon per kind of thing, from Phosphor (MIT, in `ui/icons.ts`, the same files as the prototype's `icons/`), its line and light layer follow the surface (`--icon-line`, `--icon-tone`, `--icon-tone-opacity`; a solid button swaps in `--solid-line`, `--solid-tone`, `--solid-tone-opacity`): ink on solid bright yellow on a light surface, a bright yellow line with no fill on a dark one |
| `DoneLine` | What was done, with Undo |
| `Fold` | Something that folds open or shut at its real height (a card leaving, its line, Undo) |
| `Waiting` | The waiting mark while something loads, after 0.4s; `line` is a screen's own words beside it (guidelines §4 Motion). `BusyMark` is its first three loops at half size, for a busy button |
| `FindField` | The find field, scoped to the place it sits in. `areas` puts the area switch at its start (the phone). Focus opens Find; reached with the Tab key it waits for the first letter (SRH-022) |
| `CallText` | The text of a recorded AI call in mono on a tint of the ink, laid out to read; each placeholder is a button under the highlighter that shows what it stands for, everywhere in the call, and back (CFG-047) |
| `Steps` | What an answer does while it runs: one mono line per step under an ink rule, the running one blinking, the model's thinking folded behind "Show what I was thinking" |
| `Swatch` | A small square of an area's paper, beside each paper choice and on an area's row in Back office, Areas |
| `AreaMark` | A small rounded square in an area's colour, beside the area's name on a button that picks an area (Move, "Which area is the mail for?") |
| `Avatar` | A person's round picture, or their initial in an ink circle; `big` (72 px) at the top of Your profile, 44 px in a list, 48 px on the phone's menu button, as high as the find field, `small` (32 px) next to your name in the rail |

**Four copies of one design, kept in sync.** How the app looks and moves lives in four places, and a change to
one is a change to all of them, in the same pull request where it can be:

| Copy | Where | What it holds |
|---|---|---|
| The code | `frontend/src/` (the kit in `ui/`, the screens in `screens/`) | What people get |
| The component page | `/gallery`, `frontend/src/ui/gallery/` | Every kit element in each variant and state, on every stock, light and night. A switch forces hover, focus or pressed on without a pointer (it copies the kit's own state rules), another sets large text, and replay buttons run the motion; axe runs on each state |
| The guidelines | `docs/design/guidelines.md` (look, motion, hover), `docs/design/screens.md`, this file | The rules and the timings, in words |
| The prototype | The Claude canvas "autodo design", generated by `docs/design/prototype/` | The design the owner approves |

- A new or changed kit element, variant or state goes on the component page in the same pull request.
- A new rule, timing or hover goes in the guidelines, and in `gen.py` or the screen's `.js` under
  `docs/design/prototype/` when the prototype can show it.
- The canvas boards are published from those files. Read the live boards first: the owner edits them by hand,
  and a board saved from the canvas refuses a regenerated copy (see the prototype's README). When an agent
  cannot publish, it says so in the pull request and leaves a line in the parity issue (label-free, title
  starting "Redesign parity").
- Something the app has and the prototype lacks (a login, an empty or error state) is drawn on the canvas, or
  listed in the parity issue until it is.
- Where a copy cannot follow (a canvas board for every error text, say), the pull request says which and why.

**Adding a screen.** A screen is one folder, and nothing else needs editing:
- `frontend/src/screens/<name>/route.tsx` (its path and place), the screen's components and tests,
  `texts/en.json`, and `mock.ts` with mock answers drawn from the synthetic world (`frontend/src/world/`).
- `backend/autodo/adapters/web/api/contracts/<name>.py` with its pydantic models and `ENDPOINTS`, then
  `uv run python -m tools.contract` writes `frontend/src/screens/<name>/contract.ts`. Don't edit that file.
- `backend/autodo/adapters/web/api/<name>.py` with a `router`; lists take the `AreaFilter` dependency and every item
  carries its `area`. Errors answer `{"error": {"code", "fields"}}`.
- A part in `tools/world/parts/<name>.py` if the dev seed should hold the screen's data.

**Working on it.** `cd frontend && npm ci` once. `scripts/ui preview` seeds the synthetic world into a
throwaway instance on 127.0.0.1 and runs the frontend's dev server against it, so a change under
`frontend/src/` shows at once (log in as `alex`); `VITE_MOCK=1 npm run dev` serves the app on mock answers.
`npm run check` and `npm test` are the inner loop. `scripts/ui shots [screen …] [--light|--dark]
[--desktop|--phone]` writes full-page screenshots into `.ui-shots/`: look through them before opening a pull
request that changes how a screen looks.

**Testing it.** Component tests use Vitest and Testing Library, find elements by role and text, and are
tagged with `spec(["UIX-026.a"], "name", ...)`. Browser tests are pytest-playwright against the real backend:
one module per screen in `tests/e2e/whole/`, on the synthetic world, after `npm run build`. They find elements
by `data-*` attributes, role and text, never by class names or layout tags (a devtools test rejects class
lookups); when nothing fits, add a `data-*` attribute to the component.

## Accessibility
- axe runs on every screen in both themes, on a phone and a wide screen, in English and in Dutch; serious and
  critical findings fail the build (UIX-023.c, LNG-006.a).
- Everything works with the keyboard, focus is always visible, and links inside text are underlined.
- No screen scrolls sideways at 390px wide, and no control's text overflows it, in either language (LNG-006).
  Nor does a sheet, at any width: a long web address in it breaks onto the next line.
