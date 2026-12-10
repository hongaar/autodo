# Web UI guide

How autodo's screens look, talk and are built. The requirements are in
[`openspec/specs/platform/web-ui/spec.md`](../openspec/specs/platform/web-ui/spec.md) (UIX), the library choice in
[ADR 0012](adr/0012-web-ui-components.md).

## Who we write for
Someone who runs a household or a small business and is not technical. They should be able to use every screen
without knowing what a model, a workload or a redaction profile is.

## Voice
autodo speaks as "I", to "you", in short plain sentences: a calm, slightly dry person who is good at paperwork
and does not make a fuss about it. The design behind it is in [the redesign guidelines](redesign/guidelines.md),
section 3; the requirements are LNG-008 to LNG-010.

- **One voice everywhere**, also in settings, choices and pills. autodo is always "I" and the person is always
  "you": "I always ask first", "I call you Alex", "How much I do on my own". Never "me" or "my" for the person
  ("Ask me first", "Call me Alex"), and never autodo in the third person ("Asks first", "The assistant filed it").
- **The person's own words** are the one exception: a button that is their answer speaks for them ("I've signed
  it", "This isn't for me", "Home", "Business"). Their keys start with `reply.`.
- **Say what happened and what comes next.** "I filed 23 mails." "Sign it before Friday." Messages name what
  changed; errors say what to do next, next to the thing they are about.
- **Exact numbers, dates and names.** Never "some", "a few" or "soon".
- **Sentences where something is reported**, labels only for navigation and buttons. Every sentence has a
  capital and a full stop.
- **Buttons say what happens**: "Open the contract", "Put it back". Yellow acts, ink with an arrow opens.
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

## Three layers on every page
1. **At first sight:** the label, the current value and one line of help.
2. **Explain more** (`explain()` macro): a paragraph for the curious, closed by default.
3. **Advanced** (`advanced()` macro): settings most people never change, closed by default, showing how many
   differ from the default. **Technical details** (`tech()` macro) hold internal names and raw values.

Internal names never appear outside Technical details, except where another capability's spec requires the
literal value (for example `portable` on an AI model, or an audit actor like `user:alex`).

## Glossary
What things are called on screen, for the frontend in `frontend/`. Internal names stay in the code and in
Technical details.

| Internal | On screen |
|---|---|
| scope | Area; "All areas" when none is picked |
| proposal that can be undone | Done, and a line under Put away with Put it back |
| proposal that needs the person | A question on Today, its answers as buttons ("Home", "Business") |
| todo, deadline | A card on Today: a thing to do, with when and where |
| snooze | Tomorrow; holding it gives Next week |
| dismiss | This isn't for me |
| tuning | Change how this works |
| undo | Undo right after; Put it back on the receipt |
| action log, audit | The receipt (from Put away), What I did (Back office) |
| trust setting | How much I do on my own: I always ask first / I act when I am sure / I act whenever I can |
| level of one kind of action | I ask first / I do it, then tell you; By hand when set apart from the dial |
| irreversible effect | I always ask, with the reason |
| moving money | I never do this |
| memory, facts, rules, subjects | What I know; People and things |
| egress, workloads, cost | Privacy |
| connections, LLM connection | Connections; AI model |
| health problem | A Foggy card on Today with one fix |
| instance, TLS, system status | This computer; Security certificate; How it is running |
| documents, archive | Papers |
| ledger, transactions, VAT, net worth | Money |
| search, quick jump, chat | Find or ask |
| dark theme | Night shift |

### The server-rendered pages
`ui.py` maps internal values to plain labels. `plain()` replaces them inside free text.

| Internal | On the server-rendered pages |
|---|---|
| scope | Area (never "scope" on screen, URLs under `/areas`; `plain()` rewrites it in recorded sentences) |
| scope charter | Description ("Help me write it" opens the interview) |
| subjects | People and things |
| users | Who can log in |
| modules | Features (Mail, Todos, Documents) |
| model class | Speed and cost |
| memory | What it knows |
| fact keys | Kinds of facts and links |
| workload | AI task |
| workloads page | Privacy and cost |
| tools page | Every kind of action |
| assistant behaviour | How it earns trust |
| connection | AI model |
| `local` / `cloud_small` / `cloud_large` | Runs on this computer / Fast and cheap / Most capable |
| `local_only` / `local_first` / `cloud_only` | modes, as radio cards with a sentence each |
| `identifiers` / `identifiers_and_entities` | Hide account and ID numbers / Hide numbers, names, addresses and amounts |
| `off` / `suggest` / `act_with_undo` / `act` | Never / Ask me first / Do it, I can undo / Just do it |
| `proposed` / `applied` / `stale` | Waiting for you / Done / Out of date |
| `local_dir` | a folder on this computer |
| egress | Sent to AI services |
| audit | Activity |
| health | System status |
| tools | What the assistant may do |
| actions | What the assistant did |
| TLS | Security certificate |

New internal values get an entry before they reach a template. The UIX-003 tests fail on unknown jargon.

## Languages
The frontend's texts live in flat JSON catalogues, `texts/en.json` and `texts/nl.json`, one pair per folder:
`frontend/src/texts/` for the words every screen shares (places, the area switch, the menu, card actions,
stamps, section names, trust levels, weather words, errors) and `frontend/src/screens/<name>/texts/` for each
screen. A key maps to a string with `{name}` placeholders; a count has `key.one` and `key.other`. Use a shared
key before adding a screen key. Both files of a pair hold the same keys, with the same placeholders. `uv run
python -m tools.voice` checks every catalogue against the voice above, in both languages (LNG-008 to LNG-010); the folders `screens/office` and `screens/settings` are the Back office.

The server-rendered pages take theirs from a key table instead:
Every visible text comes from the key table in `src/autodo/adapters/web/texts.py`: a key maps to its English and
its Dutch text (LNG-002, change `dutch-language`). Templates call `t("key")`, or `tn("key", n)` for a count
(`key.one` / `key.other`); Python code calls `text()` / `textn()` from `i18n.py`; scripts call `T("key")`.
English refusals from core get a `msg.*` key whose English text is the refusal, so they show in Dutch.
`uv run python -m tools.ui_texts [file …]` lists text written in place and keys that are missing or unused.
Dates, numbers and amounts go through `formats.py` (`day()`, `when()`, `number()`, `amount()`).

### Dutch tone
- Informal *je* and *jouw*, never *u*. Short sentences, as in English.
- Sentence case in headings and buttons (*Nieuw gebied*, not *Nieuw Gebied*).
- Buttons are verbs in the infinitive: *Opslaan*, *Verwijderen*, *Goedkeuren*, *Afwijzen*, *Ongedaan maken*.
- Keep product and service names as they are: autodo, Google Drive, Proton Drive, Ollama, LM Studio, OpenAI.
- Keep English loanwords Dutch people use for these things: *e-mail*, *mailbox*, *chat*, *cloud*, *app*.

### Dutch glossary
| English on screen | Dutch on screen |
|---|---|
| Home | Overzicht |
| Waiting for you | Wacht op jou |
| Your things | Jouw zaken |
| Mail | Mail |
| Todos | Taken |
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
| What the assistant did | Wat de assistent deed |
| Every kind of action | Alle soorten acties |
| How it earns trust | Hoe hij vertrouwen verdient |
| Never / Ask me first / Do it, I can undo / Just do it | Nooit / Eerst vragen / Doe het, ik kan het terugdraaien / Doe het gewoon |
| Waiting for you / Done / Out of date (proposals) | Wacht op jou / Gedaan / Verouderd |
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
| Saved. | Opgeslagen. |
| Light / Dark / Auto (Match my device) | Licht / Donker / Automatisch (Zoals mijn apparaat) |
| Getting started | Aan de slag |
| Recent activity | Recente activiteit |

## Navigation
- Sidebar: Home and Waiting for you; "Your things" (Mail, Todos, Documents, People and things); "Areas" (the
  top areas and New area); then Assistant and Settings at the bottom. Conversations open from the chat panel
  and the last section of the Assistant page, not the sidebar. The header holds Search, the System status
  button ("All good", "Needs attention", "Problem") and your menu.
- Home shows, in order: Getting started (until the model, first area and backup are set up), Needs attention,
  Waiting for you (the first few proposals with Approve and Reject; one that can't be undone says so and has
  Review instead, which opens its page; and a count per area), then deadlines, recent activity and what is
  behind. Empty sections collapse into one quiet line.
- Warnings (backups, failed jobs, a failing check) appear once, in "Needs attention" at the top
  of Home, each with a button to the page that fixes it. Other pages show only the System status button.
- **Assistant** (`/assistant`) answers five questions, each with its own section: What it did (the action log),
  Sent to AI services (egress), What it may do (per area, Every kind of action, How it earns trust), What it
  knows (per area, Kinds of facts and links) and Which AI it uses (Privacy and cost, AI models, scores). A last
  section links to Conversations. These pages show an Assistant sub-menu.
- **Settings** (`/settings`) is a home page of five groups with a state line per page: You (Your account),
  People (Who can log in), Connections (AI models, Mailboxes), Safety (Backups and recovery, Activity) and This
  computer (Name and home network, Security certificate, System status). Its pages show a Settings sub-menu.
- **An area** has three tabs (`_scope_tabs.html`): Overview (what is waiting, its mail, todos and documents,
  what it knows, what the assistant did there), What it knows, and Settings (description, features, what the
  assistant may do grouped by feature, then Advanced). The interview and the context preview open from those
  tabs. Mail links to the mail group of each area's settings (`?open=mail#group-mail`).
- On a phone, the sub-menu shrinks to its back link.

## Display principles
- Lead with what needs a decision; collapse what is fine. A section with nothing to show is one quiet line.
- Group settings by the feature they are about, and show only what differs from the default at first sight.
- Irreversible effects are never folded away: "Can't be undone, so it always asks first" stays on the row.
- Filters sit behind a "Filter" disclosure that opens when one is set.
- Lists are rows, grouped by day where time matters. One record's page is one click from its list.
- The five "kind" words: a **feature** (Mail, Todos, Documents), an **area** (Household, Business), an
  **action** (one thing the assistant can do), a **fact** (one thing it knows), an **AI task** (one job it gives
  to an AI model).
- Every page is at most two clicks from Home. The page of one record is one click from its list.
- Quick jump (`/` or Ctrl+K, or `/jump` without JS) finds pages and settings by name or synonym.

## Design rules
These hold on every page. `tests/e2e/test_design_rules.py` measures rules 1 to 4 in a browser on every page of
the inventory, in both themes; the rest are for review.

**Type.** Four sizes, set as CSS variables in `styles/app.css`. Use them by role, never by look:

| Variable | Size | For |
|---|---|---|
| `--text-body` | 1rem (15px) | Everything people read: list rows, table cells, status, errors, alerts, banners |
| `--text-control` | 0.9375rem (14px) | Buttons, inputs, selects, chips' parents, sub-navigation, radio-card titles |
| `--text-meta` | 0.875rem (13px) | Hints, help, timestamps, the second line of a row, Technical details |
| `--text-eyebrow` | 0.8125rem (12px) | Uppercase group labels and table heads only |

1. Nothing people read is smaller than 12px, and content (cells, row titles, alerts, errors, controls) is at
   least 14px. Don't use `text-xs`; use `.hint` or `.row-meta` for secondary text.
2. A neutral button is outlined (`base-300` border on `base-100`), so it never melts into the page or a card.
   Ghost buttons are for low-weight actions next to a primary one only.
3. Controls have one of two heights: `--control-h` (44px) in forms, `--control-h-sm` (36px) in rows,
   filters and the header. `btn-sm`, `input-sm` and `select-sm` give the small one; don't use `-xs`.
4. No spec IDs (`AUT-006`) or code names on screen outside Technical details.
5. **Lists of records are rows, not tables** (`.rows` > `li`): a `.row-title` in body size, a `.row-meta` line
   below, a status badge, and the row's buttons on the right (`.row-side`). Use a table only for data people
   compare across columns (activity, model scores, sent to AI services).
6. **Long text is split into lines.** Core summaries joined with "; " are shown with `lines()`: one sentence
   per line, how-to-fix steps as a bulleted list.
7. **One primary button per form**, last, left-aligned. Destructive actions ask first (`confirm_form`).
   Approve and reject use `decide()`, so every page that asks looks the same.
8. **Records with many settings collapse** (`details.task`): the summary shows the name, what it does and how it
   is set; errors and a link to its anchor open it.
9. **Lists have markers or no indent.** A bulleted list uses `list-disc pl-5`; anything else uses `.rows`.
10. One-line fields stay 28rem wide at most; only long text (a description, JSON) spans the card.
11. Status always says itself in a word and an icon as well as colour (`status()` macro), in green, amber or red.

**Brand.** The look follows the autodo brand system (Figma "Autodo brand & guidelines", direction 01):

| Token | Light | Use |
|---|---|---|
| Pine `#183D35` | `primary`, `neutral` | Primary actions, the sidebar, trust |
| Paper `#F7F7F0` | `base-200` | The page canvas |
| White | `base-100` | Raised surfaces: panels, the header, fields |
| Sage `#E9EEDC` | `secondary` | The selected item, tags, helpful boxes |
| Citron `#D5ED87` | `accent` | The mark and counts on pine only; never text on white, never a success or warning state |
| Slate `#63726A` | (`base-content/70`) | Secondary text |

Roughly paper 70%, pine 20%, citron 10%. In the dark theme citron becomes the primary colour on a pine-black
canvas. Headings use Manrope, everything else Inter (both served by the instance). Corners are 8px on
controls, 12px on cards and 16px on panels; icons are 1.5px strokes. The mark (`ui.brand()`) is one loop with
a tail: a quiet signature, not an AI sparkle. Warnings and "Can't be undone" are red or amber tags with a word;
"Can be undone" and other neutral states are sage.

**Working on the UI.** `scripts/ui preview` serves every page with synthetic data at
`https://127.0.0.1:8765/` and reloads on changes, so you can watch a change in your own browser. For an agent,
`scripts/ui shots home settings --dark --phone` takes just the screenshots it needs in a few seconds.

**Reviewing a change.** Take screenshots of every page, desktop and phone, light and dark:

```bash
scripts/ui shots
```

They land in `.ui-shots/`. Look through them against these rules before opening a pull request that touches templates or styles. A new
page goes into the inventory in `tests/fixtures/ui_pages.py`; the suite fails until it does, and from then on
the design rules, axe and the screenshots cover it.

**Testing the UI.** Tests find elements by meaning: `data-*` attributes, `id`, role, `aria-*`, headings,
links, buttons and form fields, never by class names or layout tags (`tests/fixtures/html.py`; a devtools test
rejects class lookups). When nothing fits, add a `data-testid` to the template. Restyling a page then needs no
test changes.

## Components
Built on daisyUI 5 classes. The macros live in `templates/ui.html`:

| Macro | Use |
|---|---|
| `field(key, for_id, error=…)` | A labelled setting with help from `ui.HELP[key]` and an inline error |
| `explain(text)` | The "Explain more" disclosure |
| `advanced(count, open)` | The Advanced section, with "N changed" |
| `tech(pairs)` | Technical details |
| `choice(...)` | A radio card |
| `empty(icon, title, text)` | Empty state with a first action |
| `status(kind, word)` | A status badge: colour plus a word, never colour alone |
| `confirm_form(...)` | A removal that asks first: a dialog with JS, `confirm.html` without |
| `crumbs(pairs)` | Breadcrumbs on pages below a list |
| `decide(action, back_to)` | Approve (with "Change the details first") and Reject with an optional note |
| `icon(name)` | A Lucide icon from `static/icons.svg` |

Adding an icon: copy the SVG from `lucide-static` into `styles/icons/`, then run
`uv run python -m tools.ui_build`. The same command rebuilds the CSS after any template or style change; the
`ui-assets` gate fails when you forget.

## The new app (`/next/`)
The redesigned app (ADR 0018) is a React app in `frontend/`, served at `/next/` with its JSON API at `/api/`
when the instance runs with `AUTODO_NEXT_UI=1` (the dev stack sets it). The pages above are the Back office;
the new app reaches it only through your menu.

**Navigation.** Four places: Today (the house), Mail, Papers and Money. On a phone they are the bottom bar with
the find field; from 900px wide they are the blue rail, with the find field on top of the page. Your menu (the
avatar, or your name at the foot of the rail) holds Back office and Log out. Areas are a flat list: from a second
area on, the area switch shows the area in view and offers All areas and each area. The page's paper takes the
area's stock (mint, sky, butter or lilac; pink for All areas), every list is narrowed to it, and the choice is
remembered. In All areas each card and row has its area's left edge, named for screen readers. Things open in a
full sheet on a phone and a side sheet on a wide screen; Escape closes it and focus returns.

**Design rules.**
1. Colour, type and spacing come from the tokens in `frontend/src/ui/tokens.css` only: ink on paper, the
   highlighter for the one thing to do, the stamp for what can't wait. Night shift turns paper into deep ink.
2. Fraunces for headlines and titles, DM Mono for labels and amounts, both served by the instance.
3. One yellow (primary) button per sheet. Undo is a done line under the card, not a dialog.
4. Every screen works with the keyboard, and respects reduced motion.
5. No spec IDs or code names on screen.

**Components** live in `frontend/src/ui/` and are shown in every state, on every stock, light and night, at
`/next/gallery` (axe runs on it). Use them instead of new styles:

| Component | Use |
|---|---|
| `Sheet`, `Card` | The page's sheet; a card or row, with its area's edge in All areas |
| `Button`, `OpenLink` | Yellow (does it), ink (goes on), quiet (the rest); a link that opens a thing |
| `Stamp` | A rubber stamp for a state that can't wait (Due, Overdue) |
| `FilterRow`, `Tag` | Pills to narrow a list (arrow keys move, one can be cleared); a plain tag |
| `Headline`, `Title`, `Label`, `Prose` | Type by role |
| `Opened` | A thing opened: full screen on a phone, side sheet on a wide screen |
| `DoneLine` | What was done, with Undo |
| `FindField` | The find field, scoped to the place it sits in |

**Adding a screen.** A screen is one folder, and nothing else needs editing:
- `frontend/src/screens/<name>/route.tsx` (its path and place), the screen's components and tests,
  `texts/en.json`, and `mock.ts` with mock answers drawn from the synthetic world (`frontend/src/world/`).
- `src/autodo/adapters/web/api/contracts/<name>.py` with its pydantic models and `ENDPOINTS`, then
  `uv run python -m tools.contract` writes `frontend/src/screens/<name>/contract.ts`. Don't edit that file.
- `src/autodo/adapters/web/api/<name>.py` with a `router`; lists take the `AreaFilter` dependency and every item
  carries its `area`. Errors answer `{"error": {"code", "fields"}}`.
- A part in `tools/world/parts/<name>.py` if the dev seed should hold the screen's data.

**Working on it.** `cd frontend && npm ci` once. `VITE_MOCK=1 npm run dev` serves the app on mock answers;
`uv run python -m tools.world serve` runs a throwaway instance seeded with the synthetic world (log in as
`alex`). `npm run check` and `npm test` are the inner loop; `uv run python -m tools.gate --push` runs a slice's
push checks. Component tests use Vitest and Testing Library, find elements by role and text, and are tagged
with `spec(["UIX-026.a"], "name", ...)`.

## Help texts
Every setting has an entry in `ui.HELP`: a title, a one-line hint, an "Explain more" paragraph, the page and
anchor that hold it, and quick-jump keywords. A setting without one fails UIX-004.

## Accessibility
- axe runs on every page in both themes; serious and critical findings fail the build (UIX-010).
- Everything works with the keyboard, focus is always visible, and links inside text are underlined.
- Status uses a word and an icon as well as colour. Tables scroll inside a focusable wrapper on small screens.
- No page scrolls sideways at 390px wide (UIX-001).

