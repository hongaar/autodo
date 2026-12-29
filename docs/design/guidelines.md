# autodo design: brand and UX guidelines

Approved by the owner. The living specs say what the app does; this file and [`docs/ui.md`](../ui.md) say how
it looks, sounds and moves. The prototype is the private Claude canvas "autodo design", generated from
[`prototype/`](prototype/); [screens.md](screens.md) describes it screen by screen.

## 1. Aims
- autodo is recognisable at a glance and a bit odd. It never reads like a control panel.
- Daily use is light: a short report, and the one or two things it asks of you.
- Settings read as sentences.

The app is powerful. People should feel the result, not operate the machine.

## 2. The concept: the report
autodo writes you a short report on your admin, like a forecast. You read it, do the one or two things it
asks, and leave.

There are five places. Nothing else is in the main navigation.

| Place | What it is |
|---|---|
| **Today** | The report: how things stand, what needs you, the outlook, what was put away |
| **Mail** | Everything that came in by mail, already sorted. For looking things up |
| **Papers** | Every document, put away. For looking things up |
| **Money** | Where your money stands, in sentences first, then the transactions |
| **Find or ask** | One field: type a word to find, or a question to ask |

Everything mechanical lives in the **Back office** (section 6), opened from your menu. It is never linked
from Today unless something there is broken.

**Areas** (Household, Business) are not places. They are a filter that every place shares, and each area has
its own paper colour (section 4), so you can see which one you are in without reading.

The filter is small, because most people stay in "All areas": one switch that shows the current area with a
colour dot (at the start of the find field on the phone, above your name in the rail on desktop) and opens a list of three. In All
areas every card and row that belongs to one area carries a 6px edge in the strong colour of that area (pink
`#FF6F91` is the dot for All, green `#2FC27D` Household, blue `#4A9DFF` Business): the cards on Today, the
lines of Put away, the rows in Mail, Papers and Money, the accounts, and the results in Find. A row that
belongs to no area (a backup) has no edge. Inside one area the page takes that area's paper and
the edges go.

### Today, top to bottom
1. **State headline.** One weather phrase (section 3) and one sentence. This is the whole answer to "how am
   I doing?".
2. **Needs you.** Cards, most urgent first. Each card has a title, one line of why or when, exactly one
   primary next step, and "Later" to push it away ("Tomorrow", "In three days" or "Next week"). At most three are shown; the
   rest fold into "and 4 more". There are two kinds:
   - a **thing to do** (sign, pay, reply, book). The line under the title says when and **where**: "Due
     Friday. Sign it in the parent portal.";
   - a **question** autodo could not answer itself ("Home or business?"), with the answers as buttons. An
     answer is remembered, so the same question is not asked twice.
     Its title makes sense to someone who has seen nothing else: what I would do, in everyday words. Where
     "Yes" or "No" alone leaves doubt, the answers say what they do ("Yes, remember it", "No, keep it as it is").
     A rule autodo learned has "Yes, from now on" and "Not now": it goes away and nothing is learned from it.
     Mail goes by the names on the Mail page (Needs you, For reading, put away), never by a sort's code.
3. **The outlook.** One short paragraph about what is coming, with its state where autodo knows it ("ready,
   €1,284 set aside"). The named things are links.
4. **Put away.** One short paragraph about what autodo did since you last looked. The counts are links to
   Put away (section 5).

### What a card's buttons do
Colour says what a button does, so you can tell before you press:

| On the card | What it does |
|---|---|
| **Solid ink** button in your words ("I've returned it", "Home", "Business") | Acts right there: finishes the thing or answers the question. The card gets its stamp and leaves |
| **Ink-edged** button with an arrow ("Look at the payments →", "Look at the mail →") | Opens what the card is about |
| **The card itself**, on a todo card, with a small caret on its right | A press anywhere on it opens it: what to copy, read or do, and "Not needed" |
| The done words with a tick ("✓ It's done") | On a todo card: finishes it without opening it. The card gets its stamp and leaves |
| "Later" with an alarm clock, beside the done words | A press shows "Tomorrow", "In three days" and "Next week" in a small panel under it, and a press on one of those puts the card off until then. A second press, Escape or a press elsewhere closes the panel. Holding or hovering does nothing |

The done words and "Later" are plain words with an icon, side by side, no border. Buttons with a fill or an
edge come first on a card and the plain ones without a border last, so "Look at the mail →" sits before
"Later". "Later" in an opened
card's bar works the same way, its choices opening upwards. The choices follow "Later" in the page, so the
keyboard and a screen reader reach them.

The words fit what the todo is: "I've renewed it", "I've followed up".
A todo whose title asks something never opens as a card or has "It's done": it shows its answers, and an edged link to
what it is about ("Look at the payments →"). "It's done" is for todos the person wrote themselves, or that say nothing
better.

A press that waits on the server or the browser shows at once: its button stays pressed in and faded (60%), keeps its
colour and words (or says what is happening, "Checking…") and takes no second press until the result is on the page.
After 0.4s a small scribble follows its words, the first three loops of the waiting mark in the button's own ink; on an
edged button it takes the arrow's place, and a quick press never shows it. This holds for every button, plain ones and
Undo too. After "Later", whose choices close, "Later" itself is busy. A pressed pill shows as chosen at once. No
spinner.

Solid ink always acts, an ink edge always opens, and an arrow always means a page. A step forward in a flow
(Log in, Go on, Next) is solid ink with an arrow. The same holds inside a sheet or a full screen: the done
button there is solid ink. A todo card has two plain words with an icon, its done words and "Later", and the rest of
the card opens it. "Not needed" is rare, so it is only on the opened card.

### A card, opened
- **On a phone** an opened card fills the whole screen.
- **On a wide screen** both open as a side sheet on the right. It has its own scroll and its own done bar;
  the report stays where it was behind it, not dimmed. The sheet floats: 12px in from the edges, a `sheet`
  panel with a 2px ink outline and 26px corners, so it never blends into the report. Its kind, area and title
  sit at the top, beside the close button. Its done bar is a tray in the paper colour with 18px corners; done,
  "Not needed" and "Later" are all solid ink with their icon, and keep their natural width. The opened card gets an ink
  outline on the report.

The full card, top to bottom (one way to build every side sheet, see "Side sheets" below):
1. Title, then **In short**: autodo's short read of it ("only the dates changed"), on yellow.
2. **How to do it.** In an ink outline: numbered steps in sentences, read from the mail and what autodo knows
   of the area (its rules, facts and earlier answers), and whatever gets you there fastest: a button that
   opens the portal, site or file; or the payment details or drafted text, each with Copy. A todo that came
   without steps gets them written once, the first time it is opened ("Writing how to do it…"). autodo never
   does the irreversible part itself, so this block is how the user finishes the job quickly.
   **A step's own buttons** stand under its words, at most two, ink-edged: Open a site, Copy a code, Call a
   number, Write to an address, Open a paper. Each names what it does ("Open portal.example.com", "Copy
   48-2210") and takes it from the mail, never from the AI. When a link leaves the sender's own site, a line
   under it says "The mail came from …" with a small warning icon and heavier words; no box, no red.
3. **The mail it came from.** For a todo from a mail: the mail itself, its sender, date and subject on top,
   then the start of its text with "Show the whole mail". No link to the mail: it is right here.
4. **Related.** The papers and payments it came from, the mail on the web and "Answer in Proton Mail" (or "in your mail app").
5. "Improve this", with a graduation cap: it unfolds the choices on the card itself (see "Change this from
   where you are"). On a todo from a mail, "Don't make todos like this" is the first choice in it (autodo was
   wrong; it drops the card and learns). A question and a todo that asks for a choice have "This isn't for me" in the row under it instead: it drops
   the card.
6. A bar with the done button in the user's words ("I've signed it"), "Not needed" and "Later". "Not needed" is the way
   out when the one thing to do doesn't apply: it closes the todo, with Undo, and autodo learns nothing from it. On a
   phone the done button has a line of its own, with the other two under it.

### Side sheets
Every side sheet (a todo, a mail, a paper, an event, a payment) is built from the same parts, in the same order where
they apply: In short, the question from Today, the todos, In Calendar (the events it made), how to do it, the thing
itself (the mail's text, the paper), Related, "Improve this", and What happened, its steps under
their days. "Improve this", "This isn't for me" and What happened are the sheet's foot: one block in a 6% tint of the ink, with more
room above it than between sections, so it stands apart from Related. Each is a row of 48px with its icon and words
in the display type, a hairline between them, and a caret on a row that opens in place. All rows start closed.
Opened, What happened is fine print: smaller words in the ink at 80% (4.5:1 on every stock and at night); it only tells;
what puts something right (another folder, area or category, Remove, Not a subscription) is in Improve this. A calendar event's sheet has its Change, Cancel and Remove below the foot.
- A card or box on a sheet is always the other surface, so it stands out: in the side sheet (light) it takes the
  paper's colour, on a phone's full screen (paper) the light one.
- A section's label is always above its box: the words in the mono label style with one icon, never inside
  the box.
- One icon per kind of thing, the same everywhere, from Phosphor (MIT) in its duotone weight. Its line always
  stands clear of the light layer under it: on a light surface the line takes the words' colour over a solid
  highlighter-yellow layer; on a dark surface (a solid ink button by day, the page at night) the line turns
  bright highlighter yellow and the layer is left out: In short ✦ sparkle, How to do it signpost, the mail's text article, a mail
  envelope, a paper file, money coins, Related paperclip, a question, a todo or done
  ticked circle, In Calendar blank calendar, What happened clock turning back, Later alarm clock, Answer reply arrow, Improve this graduation cap. Carets and
  arrows use the regular weight.
- Boxes per kind: In short on soft yellow; How to do it in a 2px ink outline; the mail's own text in a thin
  frame in the device's sans; a todo or a question on its own card; Related as rows, each with its icon, its
  name underlined, where it lives in small mono, then › inside the app or ↗ outside it. The sources under an
  answer in Find or ask ("Where I got this") are the same rows; they open their item in place, beside the chat.
- A mail's todos sit on the mail, each its Today card, with the done words and "Later".
  A press on the card opens the todo in the same sheet, with "Back to the mail" above its title. A paper's todos
  sit on the paper the same way, and an event's todo on the event.
- While Today asks something about an item, the same card is the first thing under In short on its sheet, under
  "A question for you", wherever the sheet is opened from. Answering it there answers it on Today, and leaves
  the stamped line with Undo. Put off on Today, it is off the sheet until it is back. On the mail it came from,
  the card has no "Look at the mail".
- A payment's possible papers come after its question, under "Could it be?" (paper file icon): each in its own
  box with its title, its date, amount and area in small mono, then Confirm (solid ink) and Not this. A row in
  Money with exactly one possible paper carries the same two buttons; a press leaves the stamped line with
  Undo. "Match a paper" (paperclip) opens the open bills and receipts as boxes, the same amount first and
  marked, with a field to narrow by name.
- A paper's In short is drawn as the paper itself, slightly turned on a panel: who it is from, one sentence,
  and its amount in yellow. Each value read from it is pressable, to correct it. "Open the original" under it
  opens the file in a new tab.

A thing to do without a known place is not ready to be a card: autodo asks where, once, as a question.

When nothing needs you, the sentence under the headline says so, nothing takes the place of part 2, and the page is mostly empty. That emptiness is
the product working; do not fill it.

### Mechanics that change
These go beyond a restyle and each needs its own OpenSpec change (section 8).

- **Do it, tell me after.** Anything reversible is done without asking and listed under Put away with a way
  to put it back. autodo asks first only when an effect cannot be undone (unchanged: constitution P3, P16) or
  when it is unsure.
- **Proposals become questions.** There is no review queue. What used to be a proposal is either done, or
  it is a question card on Today in plain words.
- **Trust is quiet.** autodo still steps down on its own after undos. Offers to do more on its own are not
  on Today; they wait in the Back office.
- **Problems are fog.** A disconnected mailbox, a failed backup or an unreachable model is one "Foggy" card
  on Today with one fix button, not a warning list plus a status button plus a "behind" section. Its title
  names what stopped ("I couldn't read your new mail."), and its line says since when and what to do next,
  never the raw error.
- **One field** for search and chat. Short input finds; a question gets an answer, with the things it used
  as links.
- **Later is a first-class answer.** Every card can be pushed to tomorrow or next week without guilt.

## 3. Voice
autodo speaks as "I", to "you", in short plain sentences. It sounds like a calm, slightly dry person who is
good at paperwork and does not make a fuss about it.

- One voice everywhere, also in settings and choices: autodo is always "I" and the person is always "you".
  Never "me" or "my" for the person ("Ask me first", "Call me Alex"), and never autodo in the third person
  ("Asks first"). So: "I always ask first", "I call you Alex".
- Say what happened and what comes next. "I put away 23 mails." "Sign it before Friday."
- Exact numbers, dates and names. Never "some", "a few", "soon".
- Sentences, not labels, wherever something is being reported. Labels are for navigation and buttons.
- Buttons say what happens: "Open the contract", "Put it back", "Home", "Business".
- No exclamation marks, no emoji, no praise for doing your admin, no guilt for not doing it.
- No machine words on Today, Mail, Papers, Money or Find: no proposal, autonomy, model, task, scope,
  workload, redaction, token. They exist only in the Back office, with the plain labels from `docs/ui.md`.

### Weather words
The state headline uses a fixed scale. The app picks it from counts, never from a language model.

| State | When | English | Dutch |
|---|---|---|---|
| clear | nothing needs you, nothing due within 7 days | All clear. | Helder. |
| mostly clear | 1 or 2 things need you, none due today or tomorrow | Mostly clear. | Overwegend helder. |
| cloudy | 3 or more things need you, or one is due tomorrow | Clouding over. | Het trekt dicht. |
| rain | something is due today or is overdue | Rain today. | Regen vandaag. |
| fog | autodo cannot see or cannot work (mailbox, storage, backup, model) | Foggy. | Mistig. |

Fog wins over the others when both apply, and the sentence under it names the other state too.

Rules for the metaphor:
- Weather words appear in the state headline, in "The outlook" as a section name, and nowhere else.
- No weather icons, no animated skies, no jokes about umbrellas.
- The sentence under the headline is literal: "Two small things today, then you're free."
- Never dramatise. There is no storm, thunder or warning level. A tax bill is "Rain today.", not a disaster.

### Where the quirk goes
| Allowed | Never |
|---|---|
| State headline, empty states, the moment something is done, first-run screens | Amounts, deadlines, errors, anything irreversible, security and recovery screens |

Examples:
- Empty Mail search: "Nothing by that name. I looked everywhere I'm allowed to."
- Last card done: "That was the last one. Go outside."
- Error: "I couldn't reach your mailbox since 08:14. Check the password." (plain, no quirk)

## 4. Look: ink on coloured paper
The app looks like a note written in blue ink on coloured paper, marked with a highlighter.

### Colour
| Token | Light | Use |
|---|---|---|
| `paper` | `#FFDDE4` | Page background when no area is chosen |
| `sheet` | `#FFF6F7` | Cards and inputs on paper |
| `ink` | `#1F2DBA` | All text, buttons (solid to act, edged to open), the bottom bar |
| `ink-deep` | `#0E1670` | Hover and pressed ink |
| `highlighter` | `#FFF04D` | The state headline and the few words that matter, as a marker stroke |
| `stamp` | `#C2271D` | Overdue, errors, destructive actions, and stamps. Nothing else |

- **Ink is the text colour.** There is no black and no grey. Quiet text is ink at a smaller size or lighter
  weight, never a paler colour that fails contrast.
- **Highlighter means "this is it".** One highlighted phrase per screen (the state headline, or "Where to do
  it"), plus small tags such as "Maybe". It is a marker stroke over the lower part of the words, so on a
  headline of two lines it never covers the line above. Buttons are never highlighter: a button is ink, solid
  when it acts and edged when it opens, so a highlight never looks pressable. On butter paper, where yellow vanishes, the highlighter is pink
  (`#FFB8C8`).
- **Paper stock per area.** The background changes with the area filter. Pink is the brand: it is the paper when
  no area is chosen, and areas use the other stocks.

  | Stock | Light | Suggested for |
  |---|---|---|
  | pink | `#FFDDE4` | All areas together |
  | mint | `#CFF3DD` | first area |
  | sky | `#CFE6FF` | second area |
  | butter | `#FFEDB0` | third area |
  | lilac | `#E3D6FF` | fourth area |

  The user picks a stock per area. Ink must reach 4.5:1 on every stock; `sheet` is the stock mixed 75% with
  white.
- **Night shift (dark theme).** The colours swap: paper becomes deep ink (`#121750`), text becomes pink
  paper (`#FFDDE4`), sheets are `#1C2370`, the highlighter is a periwinkle stroke (`#3B45C4`) with
  yellow words on it, and solid buttons are pink with `sheet` words. Area stocks
  become a tinted top edge, not a full background.

### Type
| Role | Face | Notes |
|---|---|---|
| Display and prose | **Fraunces** (variable; `SOFT` 100, `WONK` 1) | Headlines 600, prose 400 to 500. The wonky italic is for the rare aside |
| Labels and data | **DM Mono** | Uppercase section labels, dates, counts in tables, amounts in columns (tabular) |

Both are open fonts and are bundled with the app; nothing loads from the internet (constitution P1, P14).

Sizes: state headline 44, page title 32, card title 18, prose 16 to 17, label 12 mono uppercase. Nothing
people read is under 12px and content is at least 15px. Controls are 44px high.

### Shape
- **Sheets** (cards) have an 18px radius, controls 12px, the bottom bar 26px on its top corners. No shadows,
  no gradients, no outlines on cards. Depth comes from paper on paper.
- **Marks, not pictograms.** The icon set is pen marks: a tick, a circle around a word, an underline, a
  strike-through, a margin arrow, an asterisk, a paperclip. An icon never stands alone without a label, except
  search, close, and Mail, Papers and Money in the phone's bottom bar.
- **Text for a machine** (what went to an AI model and what came back) is DM Mono 13 on a light tint of the ink,
  wrapped and never scrolled sideways. A word that was hidden is under the highlighter, and a press shows what it
  stands for.
- **Stamps** are the reward. A rotated, outlined, uppercase mono word in `stamp` red ("PUT AWAY", "PAID",
  "PUT BACK") appears when something is finished, briefly, and in Put away. Never as decoration.
- **Folder tabs** mark sub-views inside Mail, Papers and Money.
- **A row that opens something** (the whole card is one press: a mail, a paper, a payment, a match in Find)
  always shows a small caret on its right, in the words' colour, so it reads as pressable before any hover.
- **The browser icon** is the wordmark's first letter: an ink Fraunces "a" (700, `SOFT` 100, `WONK` 1) on a
  pink rounded square. The app and the site use the same file (`frontend/src/ui/favicon.svg`,
  `site/static/favicon.svg`). The Android app's icon is the same letter on pink, by day and by night.

### Motion
The app is a pile of paper: going somewhere handles a sheet or leaves ink.
Every action shows where its result went. Motion is short (0.25 to 0.45s; a card leaving takes about a
second including its stamp) and never loops, except for the waiting mark, which loops only until the page is there, and its small copy on a busy button, until the press is done. Things that change height fold open and shut at their real
height; nothing jumps.

| When | What moves |
|---|---|
| A card is finished, answered or put off | Its stamp lands on the card ("DONE", "PAID", "LATER", "NOTED"). Then the card folds shut while its stamped line with Undo opens where the cards end, in one movement, so what is below moves once and by little |
| The state changes | The highlighter sweeps across the new headline and the sentence under it drops in |
| Undo | The card opens back in its place while its line folds shut |
| A row, card or event opens | It becomes its sheet: a frame runs from its place to the sheet's (0.4s), the full screen on a phone and the side sheet on a wide one, with the row on top giving way to what is in it. However it closes, also by the browser's Back, it goes back into the row (0.3s). Opened from its address alone, it slides in from the right (0.3s) |
| "and 2 more", the menu, "In three days" and "Next week" | They drop in next to the thing that was pressed |
| An area is picked | Its ink runs from the area switch over the whole page and leaves its paper behind (0.45s) |
| Copy | The button reads "Copied" with a small pop |
| Any button pressed | It dips slightly (scales to 96% for 0.12s) |
| Find opens or closes | The find field stays where it is; the page under it fades out and the next one rises in 6px (0.3s) |
| Another place opens | Going down the menu lays its page on the pile: a sheet with an ink edge comes in a little crooked, from below on a wide screen and from the right on a phone, and straightens (0.4s), while the page under it fades. Going up takes the sheet off again (0.35s). The menu and the find field stay where they are. Opening an item inside the same place does not move the page under it |
| The Back office opens or closes | It is the back of the sheet: the page turns over, one way in and the other way out (0.4s) |
| A folder tab, a folder, a week or a Back office section | What is in it is dealt from the side you go to, one after another but close together (all within 0.35s) |
| Another place, folder tab or section is current | The ink behind it stretches to the next one and snaps in (0.3s). The words it passes stay readable |
| After logging in | The page fades in and rises 6px (0.3s) |
| Something takes a moment to load | After 0.4s, the waiting mark: a pen scribbles a row of ink loops, wipes them and starts again (2.2s). A screen's own line stands next to it ("I'm adding it up."); without one, "One moment." is for screen readers only |
| A press waits on the server | After 0.4s, a small scribble (the waiting mark's first three loops, half size) follows the busy button's words, until the press is done |
| A look setting is pressed | The page changes at once, without a reload: night shift, text size, motion, language and an area's paper (UIX-030) |

A move never holds you up. The next page is there and works from the press on: what moves over or under it is a
picture of the page you leave, and what is still loading shows when it comes. Only one thing moves at a time: a page
that comes in brings its rows with it, and a press during a move ends it. A page you come back to shows what it last
showed, and is brought up to date quietly.

With "reduce motion" set on the device, or "Things move when they change" off in Settings, nothing animates and
every change is instant. The waiting mark, and the small one on a busy button, then show their loops drawn and keep still.

Timings, as the prototype's `logic.js` runs them: the stamp lands 0.05s after the press and takes 0.34s
(it thumps: from twice its size to a little small, then its size); the card folds shut from 0.5s, in 0.45s; its
line opens from 0.5s and its small stamp lands at 0.8s; at about 1s the card is gone and a card that comes into
view unfolds in 0.45s. Undo: the card unfolds at once, the line folds shut in 0.4s.

### Hover
A pointer that can hover shows what is pressable; a touch screen never depends on it.

| What | On hover |
|---|---|
| A link, a plain (underlined) button, Undo | Fades to 80%, which keeps ink readable on every stock (4.5:1) |
| A solid ink button | Turns `ink-deep` |
| An edged button | Fills with `paper`, and its arrow leans 3px forward |
| A pill or folder tab that is not chosen | Fills with `sheet` |
| A place in the rail that is not current | A light wash of the rail's text colour |
| A row that opens something | A soft ink ring (35%), which becomes the full ink ring once it is open; its caret leans 3px forward |
| An item in a menu | Fills with `paper` |
| "Later" | Fades to 80% on a card, turns `ink-deep` in a bar. A press drops its choices in under it, above it in a bar |

Hover never changes size or position, so nothing under the pointer moves.

### Layout
- Phone first. One column, 20px gutters. The bottom bar holds five tabs (Today and Calendar as words, then
  Mail, Papers and Money as their icon: envelope, paper file, coins. The icons take the words' colour; the current
  tab is a filled pill, where an icon also shows its yellow layer). On top of the page sit the find-or-ask field and
  your picture. That row leaves as you scroll down, comes back as soon as you scroll up, and stays while it is in use.
  Top-level places have no "back to Today" link; only a page opened from Today
  ("Put away") has one.
  Today is where the app opens and where the wordmark leads.
- On a wide screen the left rail holds the wordmark, Today, Calendar, Mail, Papers, Money, and at the bottom the area
  switch and your picture with your name (your menu: Your profile, Back office, Log out). Find-or-ask sits at the top of the content. Today is
  two columns: the state headline and the cards on the left; on the right the outlook and put away, which
  stay put. An opened card slides in over them as a side sheet.
- Mail, Papers and Money use the same two columns: the list on the left, the open item on the right.

## 5. The receipt
"Put away" lists everything autodo did, newest first, grouped by day, in sentences ("Put away the
Eneco invoice under Papers, Household, Energy"). Each line has **Put it back**. Lines that cannot be undone
say so. A line that covers several things ("Put 14 newsletters under For reading") can be unfolded to see
them, and is put back as a whole, not one by one. It is the only list of what autodo
did, with a small filter for what it did without asking and after asking. What changed in autodo itself (settings,
connections, logins, backups) is in the Logbook in the Back office, never here.

## 6. The Back office
Opened from your menu (the avatar: top right on the phone, bottom of the rail on desktop), labelled "Back
office". The menu also holds "Your profile", a plain page of its own at `/profile` (your name and picture, your
password, your passkeys, Log out), and "Log out":
Settings is a section inside the Back office, not a menu item of its own, and the rail has no Back office item. A plain, denser part of the app for when you want to see or
change how autodo works. It uses the same ink and type on `sheet` white instead of coloured paper, so you
can tell you have left the daily app.

| Section | Holds |
|---|---|
| What I may do | The trust setting, then every kind of action |
| What I know | Facts, rules and preferences per area; people and things |
| Connections | Mailboxes, the AI model and AI services, storage and backups |
| Areas | Each area with its paper and what it is about (earlier versions kept); add, rename, make default, remove an empty one |
| Privacy | What is sent to AI services, and how much it costs |
| This installation | Name, network, certificate, system status, version, who can log in (picture or initial, passkeys) |
| Logbook | What changed in autodo itself and who did it, by day: settings, connections, logins, backups, and what people did by hand |
| Settings | Section 7 |

**What I may do** has one setting on top, "How much I do on my own", with three positions: I always ask first (asks
before everything), I act when I am sure (does what can be undone and tells you after, asks where it is less sure), I act
whenever I can (does everything that can be undone). Below it every kind of action is a row, grouped by Mail,
Papers and Money, with two levels in words: "I ask first" and "I do it, then tell you". A row follows the
setting on top until you change it; then it is marked "By hand" and one press puts it back. Kinds that cannot
be undone show a lock and "I always ask" with the reason, and paying or moving money shows "I never do this". Each
section's line on the Back office home says its state in one sentence.

## 7. Settings: two views of one store
Every setting has a key, a type, a default, a plain name and one line of help. There are two views of the
same values; changing one changes the other.

**Settings (the easy view).** About a dozen settings, written as sentences with the control inside the
sentence, grouped under You, Trust, Today, Look and Cost. Settings holds nothing another Back office section changes, so an area's paper is set in Areas. A choice shows all its options as pills;
a wrong value is refused in a line under the sentence, which says what was kept. For example:
- "I call you [Alex] and write in [English]."
- "How much I do on my own: [I always ask first | I act when I am sure | I act whenever I can]." This one dial sets the level of every
  reversible kind of action. Irreversible ones always ask, and the sentence says so.
- "Household is on [pink] paper."

**All settings (the full view).** Every setting in one searchable table, like VS Code's settings editor:
- search first, across names, help text and keys;
- a mark on every row that differs from its default, a "changed only" filter, and reset per row;
- the right control per type (switch, choice, number with unit, text), validated as you type, with the
  refusal next to the field;
- **Edit as text** shows the same settings as one text document: one `key = value` on a line, `#` for a
  comment, the wrong line numbers in stamp red. It is checked before it is saved, a wrong
  line is pointed out with the reason, and nothing is applied until the whole document is valid. The table
  and the text always round-trip.

**Change this from where you are.** An opened todo card has "Improve this", which unfolds only the corrections
that are about this todo, in the tinted foot, lined up with the words of its row. No box and no headings: each is an
underlined line with a smaller line under it that says what comes of it or whom it is about.
- "Don't make todos like this", on a todo from a mail: it drops the card and learns from it;
- "No more todos from this sender", with the address under it, noted at once on a line with Undo.

Each correction asks one thing: another folder and another area are two of them. A todo that isn\'t from a mail has
nothing to improve, so it has no "Improve this".

What is about a whole area is not here: "Todos from mail" is on the area's page in the Back office.

An opened mail without an open todo works the other way round: under To do, one quiet line says why it has no
todo, with "Make a todo from this" as an underlined link (no icon: the label has it). autodo writes the todo
from the mail, moves the mail to Needs you, and learns that mail like it gets a todo; a line offers Undo.

Other cards link to the Back office.

Secrets (passwords, keys, recovery) are never in the table or the text. They keep their own guarded screens
under Connections and You.

## 8. Not doing
- No mascot, no character art, no weather pictures.
- No dashboard of widgets and no customisable Today.
- No second accent colour for decoration. Colour comes from the paper stocks.
- No feature that sends, pays or deletes on its own. The design shapes how autodo talks about its work,
  not what it is allowed to do.
