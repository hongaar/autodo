# autodo design: the screens

What the approved prototype shows, screen by screen, for whoever writes the specs and builds the screens. The
concept, voice and look are in [guidelines.md](guidelines.md). The
prototype itself is a private canvas, so the pictures here (in `screens/`) and the generator in `prototype/`
are the record. Where this file and a picture disagree, this file wins; where it is silent, the guidelines
decide.

All data in the pictures is made up.

## Rules that hold on every screen
These came out of the owner's feedback and apply everywhere.

- **One voice.** autodo is "I", the person is "you". Never "me" for the person, never autodo in the third
  person. Also in settings, choices and button-like pills ("I always ask first", "I call you Alex").
- **Three kinds of button.** Solid ink acts right here and now; with an arrow it is a step forward in a flow
  (Log in, Next). Ink-edged with an arrow opens something. Plain underlined text is secondary. A button says
  what happens.
- **Done things get a stamp and an Undo.** The item folds away or is struck through, a small red stamp says
  what happened ("Put away", "Put back", "Connected"), and one press undoes it.
- **Opened things.** On a phone an opened item takes the whole screen, grows out of the row that was pressed and has a
  "‹ Back" on top. On a wide screen it is a floating sheet on the right (12px from the edges, 456px wide, 2px
  ink border, 26px corners, its own scroll) and the row it belongs to gets an ink outline. Something to read
  (a mail, a paper) gets a wider sheet: 40% of the window, from 456 to 720px.
- **What happened.** Every opened mail, paper, todo, calendar event, payment and subscription ends with "What
  happened": the last row of the tinted block at the sheet's end, closed until you open it. Opened, it is fine print,
  smaller words in the ink at 80%. It is the item's whole story, newest first, each
  day a heading ("Thursday 24 December") with a fainter rule above the next one. Each step has its time, shown once when
  steps in a row share it, who did it in bold (autodo, or You) and what, naming the folder, label or area. "Put it back"
  follows the sentence of a step autodo can undo; it strikes the step through, with a stamp and an Undo. Under it come
  autodo's reason, once in the story, and "Learned from you" when your earlier corrections taught it. A question
  autodo asked and your answer are a step each. On a payment and a subscription a line above the steps says where it is. Days in a step read as days ("put it off until 17 December 2026").
- **Improve this.** The row above What happened, closed too, on whatever can be put right: a todo from a
  mail, a mail, a paper, a payment and a subscription. Each correction is an underlined line with a smaller line under it that says what comes of it: "Move to
  another area" on a mail; "Move to another folder", "Move to another area" and "Remove" on a paper, or until when it is
  kept; "Move to another category" on a payment; "Give it another name", "Not a subscription" and "It has stopped" on a
  subscription. One that asks something keeps its words in place, asks it under them without a box, and ends with
  Cancel.
- **Places.** Today, Calendar, Mail, Papers, Money. On a phone: a bottom bar with five tabs (Today and Calendar as
  words; Mail, Papers and Money as icons), and a row on top with the find field and your picture. That row leaves as
  you scroll down and comes back as you scroll up. On a wide screen: the blue rail on the left, all as words, the
  find field on top of the page.
- **Areas are a small switch.** One control that shows the current area with a colour dot; it opens a list of
  three. On the phone it is the dot that starts the find field, which then says "Find in Household, or ask"; on a wide
  screen it sits above the name in the rail. With one area there is no switch and the magnifying glass starts the field. Picking an area changes the paper colour of the
  whole page. In "All areas" every card and row that belongs to one area has a coloured left edge for it: Today
  cards, receipt lines, rows in Mail, Papers and Money, accounts, and results in Find.
- **Your menu.** The avatar (right of the find field on the phone; bottom of the rail next to your name) shows your picture, or your initial without one. It opens a menu with "Your profile", "Back office" and "Log out"; inside the
  autodo app for Android also "This phone", after Your profile. Nothing else leads to the Back office, and
  Settings is inside it.
- **Night shift** is the dark version of every screen; every colour comes from the same six values.

## 1. Today
![Today on a phone](screens/today-phone.png) ![Today on a wide screen](screens/today-wide.png)

- The headline is one of five weather words, worked out from what needs the person: All clear, Mostly clear,
  Clouding over, Rain today, Foggy (autodo cannot see something, for example a mailbox that needs a new
  sign-in). One sentence under it says how much there is.
- Then the cards that need the person, most urgent first, at most three shown and "and N more" under them.
- A card has a title, one line of why, and one next step:
  - a question is answered on the card with solid ink buttons ("Home", "Business");
  - a todo opens with a press anywhere on its card, which has a small caret on its right. Its done words ("✓ It's
    done") and "Later" are plain text on the card; "Not needed" is only on the opened card;
  - a todo that asks for a choice ("New subscription: … Keep it?") is a question: "Keep it", "I'll cancel it" and
    "Look at the payments →". "I'll cancel it" turns the card into the todo "Cancel …", with
    "✓ I've cancelled it". Undo asks again.
- A question that came from a mail has "Look at the mail →" beside its answers. It opens the mail in a side sheet
  over Today, so Today stays where it was.
- Buttons with a fill or an edge come first on a card, plain ones without a border last.
- "Later" (with an alarm clock) on a card opens "Tomorrow", "In three days" and "Next week"; a press on one of
  those moves it there.
- **Today**, a short list of today's events (time, or "Day 2 of 3" for a stay; title, place; a Maybe with Keep
  and Not right) and a link to the Calendar: after the cards on a phone, at the top of the right column on a wide screen. Not shown on a day
  without events.
- Under the cards two paragraphs in prose: **The outlook** (what is coming, with links) and **Put away** (what
  autodo did since yesterday, with counts that link to Put away).
- A newer version of autodo is a sheet of its own under the cards ("Version 1.2.0 is out"), with one solid button, "Update"
  or "Update tonight", or the edged "Show me how →", and "Not now". It is no card: it changes no headline and no count.
  "Not now" and "Update tonight" leave a stamped line with Undo.
- A failure shows once, as a todo on Today with the fix. No status badge elsewhere.

## 2. A card, opened
![A card opened on a phone](screens/card-opened-phone.png) ![A card opened on a wide screen](screens/card-opened-wide.png)

- Top to bottom: what kind of thing it is and its area and the title (beside the close button on a wide
  screen), "In short" (autodo's explanation), "How to do it" (numbered steps, written once on first open when
  the todo came without them, each with its own buttons: open a site, copy a code, call, write, open a paper), "The mail it came from" (sender, date, subject and the start of its text, with
  "Show the whole mail"), "Related" (papers, payments, the mail on the web, "Answer in Proton Mail" (or "in your mail app")), and
  the tinted block at the end: "Improve this" on a todo from a mail, "This isn't for me" on a todo that asks for a choice, and What happened.
- Actions: one solid ink button that says the thing is done, in the card's own words, "Not needed" to close it without
  doing it, and "Later" ("Tomorrow", "In three days" or "Next week"). "Improve this" unfolds the corrections for this todo:
  "Don't make todos like this" and "No more todos from this sender", on a todo from a mail.
- autodo never sends, pays or signs. A draft is opened in the person's own mail app.

## 3. The receipt
![The receipt on a phone](screens/receipt-phone.png) ![The receipt on a wide screen](screens/receipt-wide.png)

It is a child of Today, not a place.

- The one list of everything autodo did, by day, with tabs All, Mail, Papers, Money and their counts. Things that
  belong to no tab, such as an appointment put on the Calendar, are under All as "Other". Each line is its own card,
  with whether autodo did it without asking or after asking.
- A small filter under the tabs shows everything, what autodo did without asking, or what it did after asking.
- Backups, logins and changed settings are not here: they are in the Logbook in the Back office.
- The sentence on top, and the counts beside the lines on a wide screen, say what autodo did since yesterday. The
  tabs count every line listed.
- Similar lines are one line ("Put away 14 newsletters") with "Show them".
- "Put it back" undoes a line: it is struck through, stamped "Put back", and can be undone again. A grouped
  line is put back as a whole or not at all.
- A line with nothing to put back says "Nothing to put back."

## 4. Mail
![Mail on a phone](screens/mail-phone.png) ![Mail on a wide screen](screens/mail-wide.png)

- One sentence on top says the state. Four folders: Needs you, For reading, Waiting, Put away.
- A row is the sender, the date, autodo's one-line summary, and "On Today" when it has a card.
- Waiting holds the mails you sent that ask something and have no answer yet. Their row says "You, to …" and
  how long it has waited. Opened, "Waiting for an answer" says what you asked and the day a follow-up todo comes,
  with "They answered" and "No answer needed" (both put it away, with Undo). An answer that comes in ends the
  wait by itself. With no answer after the days in Settings ("Follow up on mail you sent", 5 by default, or
  Off), a todo "Follow up: …" comes on Today and the mail moves to Needs you.
- An opened mail shows: its sender, date and area and its subject at the top; "In short" (only when autodo
  wrote a summary); its question from Today, the same card, answered right there; its todos, each its Today card, with its done words and "Later" (a press on it
  opens the todo in the same sheet, with "Back to the mail" above its title, in place of the line with its kind and area); or, for a mail autodo was unsure
  of, "Which kind of mail is this?" with "Something to do", "For reading" and "Nothing, put it away"; for a
  mail autodo could not place surely, the Today card "Which area is the mail from … for?" with the areas as
  answers, its own last (another area moves it with its paper and todos, with Undo); or,
  for a mail without an open todo and without a question that proposes one, under To do one line on why it has none with "Make a todo from this" as an
  underlined link (autodo writes the todo, moves the mail to Needs you and learns, with Undo); "In Calendar",
  the events it made, each with its day, time and place, a Maybe with Keep and Not right, a past one dimmed, a
  cancelled one struck through, each opening in Calendar in its week; "The
  mail"; "Related" (attachments that link to Papers, "Open in Proton Mail" or Gmail when the mailbox names its
  web mail, and "Answer in Proton Mail" (or "in your mail app")); and What happened. Its bar says "I put it away when its
  todos are done." while it has todos, and that is what happens, also to a mail for reading; a todo turned down
  leaves the mail in For reading.
- With more than one area, an opened mail has "Move to another area" in "Improve this". Pressed, its words stay where they are, the line
  under them says what goes along (its papers, to the same folder, and its todo), and one edged pill per other area
  comes under that, with Cancel. No box around it. Pressing an area moves the mail
  at once and leaves a "Moved" line with Undo.
- The mail itself is autodo's own reading view, never the sender's HTML: headings, paragraphs, lists, and
  labels with their values, in a thin ink frame and the device's own sans, so the sender's words read apart
  from autodo's. A link shows its own words with a small outbound arrow and names its site on hover;
  long words wrap, so nothing scrolls sideways.
- "Put it away" is the one solid ink action on an opened mail for reading. Beside it, on the same row, sits the
  underlined "Always put mail like this away": the mail becomes noise, autodo keeps it as an example, and one
  "Put away. I'll put mail like it away too." line has Undo. On a phone the two still share one row; the
  underlined one wraps in its own place when the row is narrow. A mail with a card cannot be put away from Mail;
  that happens on the card. With "Tidy this mailbox" on, putting away also moves the mail out of the mailbox's
  inbox, and Undo brings it back.
- On the phone's ink action bar a solid button is the opposite surface: light, with the bar's colour for its
  words and the page's icon look (a line in the words' colour over the highlighter fill by day).
- A card for reading has "Put it away" at its bottom right, a check and bold words: the same as on the opened mail,
  without opening it.
- For reading has, from two mails on, "Put all 5 away" above its list at the right, drawn like a todo card's done (a check and bold words, no edge): it puts away every mail the list
  shows (in the area picked) and leaves one "Put away" line, "5 mails for reading put away.", whose Undo brings
  them all back.
- Newsletters and other noise are not listed. One sentence gives the count and links to Put away.
- The find field is scoped: "Find in mail, or ask".

## 5. Papers
![Papers on a phone](screens/papers-phone.png) ![Papers on a wide screen](screens/papers-wide.png)

- "Add a paper" on top; the result ("Reading it…", then a "Put away" stamp and where it went) shows right under
  the button.
- Under it, only when something needs a look: "From your Inbox folder", the files dropped in the Inbox folder in
  the last 7 days that I could not finish, each with a stamp. "Not added": a statement I couldn't add to Money
  (download it again and put it in the Inbox folder) or a file I couldn't file. "Waiting": I read it once
  the AI answers again. "Check": "Is it for Household? I wasn't sure, so I put it there, in Letters."
  with a solid ink "Yes, Household" and an outlined "Move to another area", which opens "Move it to" with a button
  per other area, each with its colour square, as on an opened mail; one press moves it, keeping its folder.
  Either answer leaves a line with Undo. The summary then counts them ("3 files from your Inbox folder need a
  look.") instead of "Everything is put away."
- Then the folders as tiles with counts, then "Just in". Every tile is equally high and has its tab.
  A name takes three lines at most, and its words stay whole.
  A folder shows only when it holds a paper, of any year; with papers of other years only it is outlined, with 0.
- A year switch (2026, 2025, Older) on the home and inside a folder. Pressing the chosen year again shows all
  years.
- A folder can hold subfolders, shown as outlined tiles; the back link names the parent ("‹ Bills").
- With nothing put away yet, the summary says "No papers yet." and one sheet under "Add a paper" says that papers
  from mail land here by themselves and that I make the folders; no folders or year switch.
- An opened paper starts with In short drawn as the paper itself: who it is from, a sentence of its kind and
  date ("Invoice from Eneco, dated 1 Dec 2026."), and its amount in yellow. Pressing a value corrects it.
  "Open the original" under it opens the file in a new tab. Then its question from Today, its todos, each a todo card done right there,
  its events under "In Calendar" as on a mail, Related (the mail, the payments) and What happened.
- A receipt or invoice for something that lasts (from € 50) says under In short how long it is covered ("Under
  warranty until 2 November 2028, 2 years by law."), and Related lists the thing "in What I know". A manual
  joins the thing it is about the same way. There is no list of warranties of its own.
- "Improve this" has "Move to another folder" ("Now in Bills, Energy."),
  with more than one area "Move to another area" ("It goes to the same folder there."), and "Remove". Another area is one
  press on a pill with its name. Another folder lists the area's folders, each with its
  subfolders on a second line and "Now here" where the paper sits; pressing one steps into it: "‹ All folders",
  its name, "Straight in Bills", its subfolders to pick, and "+ New folder in Bills". "Move to Bills, Water"
  moves it. Each move leaves a line with Undo. "Remove" closes the paper and leaves a "Removed" line with Undo
  above the list. A bill, receipt or statement shows instead until when it is kept. People never make, rename
  or remove folders: filing makes them, and one left empty goes away by itself.

## 6. Money
![Money on a phone](screens/money-phone.png) ![Money on a wide screen](screens/money-wide.png)

- Up to six sentences, each with one highlighted figure and "How so?": to pay, owed to you, VAT set aside, what
  went out this month, what goes out every month on things that come back, what you have all together. The
  business ones show only when Business is in view.
- "What went out this month" names the two categories most went to, then the category furthest over its
  limit, else the one with least left. Its "How so?" lists every category with spending this month: name (with
  "New" for one added this month), its limit line ("€8 over your €50 limit", "€30 left of €500"), else
  "Usually about €120", else "New this month", and its amount. Pressing one shows it in In and out and scrolls
  there. Over a limit shows only here: no card on Today, no todo.
- "Comes back" (top of the right column on a wide screen, under the sentences on a phone, where it starts
  folded behind "Show what comes back" with how many things come back and how many are new or went up): one row per
  subscription found in the payments, with who, what it is, how often, the next date, the amount and at most one
  tag: New, Went up, Cancel by for a plan that is not monthly, "Fixed until <date>" for an energy, phone or
  internet contract in its fixed term, else "Runs on monthly". "What it is" is the contract's kind (Energy,
  Phone plan, Internet and TV). Its payments in In and out say how often.
- An opened subscription shows the amount and how often, In short, its question or todo from Today (answered
  right there, such as "Compare offers"), then Contract when a contract set its terms (Kind, Fixed until,
  Notice, After that, Phone paid off, where they came from, which todos come, "Change the contract"), else
  Dates (Renews on, Cancel by, where they came from, whether a todo comes, "Set the dates"), For,
  the latest four Payments with a rise marked Up, Related (its contract), "Improve this" with "Give it another
  name", "Not a subscription" and "It has stopped" ("I can't cancel anything for you"), and What happened (its area, when it was found). Each answer leaves a line with Undo.
  Another name shows everywhere, also on its payments; its sheet then says "Paid to <the bank's name>".
- Under the title: "I can only look. I can't pay or move money." "In and out" has an account picker on its heading line: a pill (not a card) with "All accounts" or one account and its balance; its list shows each account with its area dot and balance, and picking one narrows the payments.
- The list groups the accounts as Everyday, Savings and Investments, leaves out a group with nothing in it, and
  ends with "Add an account". A savings account shows its interest this year in its summary. An investment account
  shows how much it is up or down "since you started", what you put in and what it paid out in dividends. A move
  between two of your own accounts is listed once.
- "Add an account" is for savings or investments no bank connection shows: Name, Kind, Area (edged pills with the
  area's colour square), Worth and On, What you put in so far, and "Which payments go there?" with the names you
  paid. Such an account has "Update the value", "Change this account" and, in that sheet, "Remove this account".
  An account from a bank has only "Change this account", with its name and kind. Each leaves a line with Undo.
  autodo never asks for a new value.
- An account whose balance its payments don't explain says how much and since when. After a week that line becomes
  a box that asks "What is it?" with "It's interest" and "Use the bank's balance". Interest a bank adds to the
  balance is one row a month, "Interest, December", with "So far" until the month is over; opened it shows how it was
  worked out. Today asks about it once. "Change this account" says how interest comes in.
- Beside "In and out" a round filter button (funnel icon) lists "Every category", this month's categories
  with their amounts and last "Not sorted yet". It is always there, also before anything went out. A chosen category shows as a highlighted chip with × under the heading, with what went out
  on it this month, what is usual, its limit, and "Set a monthly limit" or "Change the limit" (an amount per
  calendar month for one area; "No limit" removes it). A category in more than one area asks to pick an area
  first. On a phone the account picker moves to its own line when the heading line is full.
- "In and out": rows with who, date, category, what it was matched to, how often it comes back, amount. A row that needs no
  paper says nothing about papers. "On Today" when it has a card. A payment
  that could pay one paper says "Could be: <paper>" with Confirm (solid ink) and Not this on its row; with more,
  "2 papers could fit". A press leaves a stamped line with Undo on the row.
- An opened payment shows the amount, its state (Matched, Needs you, No paper yet; nothing when it needs no
  paper), In short why, the
  question about it, answered right there, "Could it be?" (each possible paper with Confirm and Not this),
  "What the bank says", Related (the papers it pays), "Match a paper" while it pays none, Category (its
  category as a tag and why it is there under it), "Improve this" with "Move to another category", or "Pick a category" (every
  category as small pills, a dashed "New category" among them, and "Not spending" apart; a pick moves every payment to
  that name, with Undo), and What happened (its area and folder first).
- In short on a payment that needs no paper says the first that applies: that it comes back and when next, how many
  payments went to that name that month and their total, or when the last one was. With nothing to say it is not there.
- "Match a paper" lists open bills and receipts in the payment's currency from every area, the same amount
  first (marked "Same amount") and then the closest date, with "Narrow by name". One press links it, with Undo.
  Not this means the paper is never suggested for that payment again.
- Before any bank statement, one sheet replaces the rest: "I haven't read a bank statement yet, so I can't tell
  you about your money.", how to give me one (a statement file, MT940 or CAMT.053, put in Papers) and an ink
  button "Add a statement in Papers".
- The account menu says where each account's payments come from: "Fakebank, fetched 9 December" or its latest
  statement file.
- No charts. Nothing on this screen reaches the bank: it changes only which papers a payment pays, its category,
  your accounts' names, kinds and values, the limits, and what you say about a subscription.

## 7. Find or ask
![Find on a phone](screens/find-phone.png) ![Find on a wide screen](screens/find-wide.png)

- One field. Focusing it on any screen opens Find at once; Close (and Escape) goes back to that screen. The
  field stays where it is, on top of the page. Reached with the Tab key it waits for the first letter before Find opens,
  so the keyboard can pass it. A word
  finds; two or more words also offer "Ask me this as a question" with a solid ink Ask.
- Matches come in four groups, three each: People and things, Mail, Papers, Money.
- People and things are found only here. A row unfolds "What I know" in place.
- A Mail, Papers or Money result opens in place with the short version, its question from Today under In short, and
  "Open in Mail / Papers / Money →".
- Asking opens the answer as a conversation: the question on the right as a bubble, then the steps as they
  happen, one mono line each under a thin ink rule ("Searched for “eneco”: 2 found"), the running one
  blinking. When the AI model thinks first, "Show what I was thinking" unfolds its thinking under the steps; it is
  never kept.
- An answer is prose, with "Where I got this" underneath: each source opens in place like a result, beside the
  conversation on a wide screen and over it on a phone, so the chat stays where it was. When autodo does not
  know, it says so. Its steps fold under "How I found this (n steps)".
- Under the answer, "Ask on about this" with a solid ink Ask asks a follow-up in the same conversation. While an
  answer runs, the box rests and an ink Stop with a square takes Ask's place. A stopped answer keeps its
  steps, says "Stopped." and offers "Ask again". Leaving and coming back picks up the answer where it is.
- Empty: "Recent chats", the five latest conversations with their day, and "Show all n chats" to unfold every
  earlier one in place; then a few things to try.

## 8. Back office
![Back office on a phone](screens/backoffice-phone.png)

Plain off-white, thin ink
rules, no coloured paper, no rail: you can see you left the daily app. "‹ Back to Today" top left, the page's
name right.

On a phone the home is a list of nine sections, each with one sentence of state. On a wide screen the
sections are a plain menu on the left.

**What I may do** ![](screens/backoffice-may-wide.png)
- One setting on top, "How much I do on my own": I always ask first, I act when I am sure (the default), I act
  whenever I can. One sentence explains the chosen one.
- Below it every kind of action, grouped by Mail, Papers, Money, each with two levels: "I ask first" or "I do
  it, then tell you". A row follows the setting on top until it is changed by hand; then it is marked "By
  hand · reset".
- Kinds that cannot be undone show a lock and "I always ask" with the reason. Paying or moving money shows "I
  never do this".

**What I know** ![](screens/backoffice-know-wide.png)
- Three lists: People and things, Rules, Facts. Every item says where it comes from (a paper, "you told me",
  "I learned this after you did it 4 times") and has "Forget this" with Undo.
- A field on top, "Tell me something to remember", adds a fact.
- Facts starts with each area's summary, under "In short, when it doesn't all fit", once its facts and rules have
  grown too long to send whole: the text, "Made from 176 facts and 12 rules" and "What it's made from", a side
  sheet listing them. It has no Change and no Forget this: autodo makes it again overnight from the facts and rules.
- A fact or rule has "Change": the side sheet holds its text and its area ("Move here"), saved together with
  Save. The row then shows the new text and area, stamped Changed.
- Rules also list the examples learned from what you did ("No todo for mail like “Sale ends tonight” from
  news@shop.example."), with "Forget this" and Undo, and no "Change".
- A person or thing has "Change": the side sheet lists "Same as …" for each other one of the same kind in its
  area, and its area. Same as leaves the merged row struck through ("Now one with Noor"), with Undo. One that
  may be a duplicate says "Maybe the same as Noor", with "Same as Noor" as its action and "Not the same".
- A thing bought with a receipt says on its row "Under warranty until 2 November 2028" (or "Warranty ended on …").
  Its Change sheet has a Warranty part: until when, "2 years by law" when autodo counted it, and the day it was
  bought with the shop, amount and "Open the receipt". "Change" (or "Add one") sets the day bought and the end
  date; left empty, the end is 2 years after the day bought. No todo on Today.

**Connections** ![](screens/backoffice-connections-wide.png)
- Mailboxes, bank, AI, AI services, cloud storage, papers and backups. Each row has a state word (Fine, Needs
  you, On, Off) and at most one button: solid ink when it acts right there ("Sign in again", "Make one now", "Try
  again"), ink-edged with an arrow when it opens a sheet ("Add cloud storage →", "Choose where →"). Every button that
  adds something looks the same and has the same space around it, in a row or under a group. Passwords and keys are never shown.
- Cloud storage works like AI services: each connected service (Proton Drive, Google Drive) with its account and
  "Change" (which holds "Disconnect", asking first and deleting nothing there), then "Add cloud storage". The
  backup row is always there: "Backup, to your Google Drive" with "Make one now" and "Change" (any connected
  service, or no backup), or "No backup", which needs you. The backup row names its folder and has "Change the
  folder".
- The papers row, above the backup, is always there too: papers also kept in a connected service (in its papers
  folder, `autodo papers` at the top of the service until moved with the row's "Change the folder"), in a folder
  on your computer, or "not
  available outside the autodo app" (Off). Its "Change" sheet says first that those files are not locked; picking
  the folder on your computer while none is there shows the launcher command `autodo papers ~/autodo-papers`, and
  stopping asks whether to leave the files. The Inbox folder is mentioned only where it exists: in the papers
  folder on Proton Drive, or in the folder on your computer.
- A "Tailscale" group, always there: "Open from anywhere" (Off with "Turn on", which asks for the Tailscale key
  first when none is kept; On with the `ts.net` address your devices open on your tailnet, and "Turn off"), the
  "Calendar feed" row while a public feed is on (its own address, `autodo-feed.….ts.net`, with Pause), and "Tailscale key"
  ("Add a key" or "Change the key"; the key is never shown).
- Once another computer uses the same data, a row below the backup says who makes the changes, with one action:
  "Changes are made here" (or "Hand over" when someone asks), "Read-only here" with "Ask to take over" and then
  "Withdraw", "Take over" for a computer not seen for a while (asking first), or "Two versions of your data" with
  "Choose one" (a sheet with each version's machine and numbers) and afterwards "Delete the other version".
  Alone, there is no such row. A service's "Change" sheet also holds "Use other data from …": the other autodo
  data in that account, then its login name and password, naming first the changes here that no copy holds.
  On Proton Drive it also takes "Not listed? The folder it is in" with "Look there", for data moved out of
  `autodo/`; Setup's "Use your existing data" has the same field.
- "Change the folder" opens a sheet with one field, a path from the top of the service with `/` between folder
  names. It says what saving does (moves the folder with everything in it, deletes nothing), shows "Moving…"
  while it runs, and says why a path is refused: not a folder name, already there, inside one of autodo's
  folders, or, for the backup, another computer uses this data. On Google Drive it warns that a parent folder
  you made yourself shows up a second time. A service's "Change" sheet names both folders with links to these
  sheets.
- AI has four rows: the model I use ("Choose another model"), searching by meaning (On with its model, or Off
  with "Turn on"), hiding names and numbers (On or Off; turning it off asks first, naming where the text
  would go), and this month's cost against the limit ("€ 3,12 of € 10 spent this month") with "Change the
  limit", a sheet for the monthly limit (empty is no limit) and the currency the AI services bill in. AI services lists each service with "Its models", "Change the key" for a key, and "Remove", then
  "Add an AI service".
- Every form opens in the side sheet, never inside a row, so rows never shift: choosing a model (grouped by
  service, with prices), a service's own models, adding a service (OpenRouter sign-in, a guided key with the
  provider's key page and a spend-limit tip, LM Studio or Ollama found here), a new key, a typed price, a
  mailbox's "Change" (its details, below), adding cloud storage (a sign-in, then
  "Connecting…" while it is set up), a cloud service's "Change" (its folders and "Disconnect"), a folder's "Change the folder", where
  the backup goes, and where papers are kept.
- A mailbox's "Change" opens its details, each change saved straight away: the sign-in ("Change the sign-in";
  an empty password keeps the stored one), the certificate for a self-signed server (its fingerprint, "Trust
  it"), "Tidy this mailbox" (a switch, and its settings: labels, the folder for done mail) and "Bring in older
  mail" (count first, then bring them in). Adding a mailbox whose server shows a self-signed certificate opens
  "Trust this certificate?" straight away. The web mail link follows the mailbox's preset and is no setting.
- A group with nothing in it says so in one line. An empty Bank offers to connect a bank, and says a statement
  file put in Papers is read too.
- Bank lists each connected bank with its accounts and their areas, "I can only look.", when it last fetched and
  when the bank's permission ends, with "Fetch now", "Change" and "Remove"; a refused permission or one about
  to end says why and needs you ("Renew", or "Change the key"). Below are accounts read
  only from statement files, then "Connect a bank".
- "Connect a bank" opens one list with "Find your bank or broker": every bank and broker alike, without naming
  the service behind it, and "Your bank is not in the list?" with how to give statement files. Choosing a bank goes straight
  to signing in there (in a new tab, with "The address you landed on" for another device), or to its read-only
  key (Trading 212: the key and its secret, with what to tick in its app; a missing permission is named). "Change
  the key" opens that same sheet for the connection and keeps its accounts and areas. The one-time setup with its public key comes only before the first such bank. Then "Which area is each
  account for?": the area buttons with their colour, and "Leave out", per account; a business account says the
  free use counts as a trial there. When no account came back, nothing is connected and a line says why: link the
  accounts at Enable Banking first (with "Open Enable Banking").

**Areas**
- One row per area: its paper swatch, name, what it is about, its paper and how many things it holds, and
  "Default" on the default area. "Add an area" sits below the rows.
- Opening an area shows its name and "What this area is about" (earlier versions listed under it), its paper
  as rows with a swatch each, which mail becomes a todo in it ("Todos from mail", as pills that apply at once), "Make this the default" and "Remove this area". Removing is refused, with the
  reason, for the default area and for an area that still holds things.

**Regional settings**
- What counts for everyone who logs in on this computer: the language (the screens, and what autodo writes and
  asks the AI in) and the time format (24-hour, 13:30, or 12-hour, 1:30 PM), each as pills that apply at once.
- Its state line names both: "English, 24-hour time. For everyone on this computer."

**Privacy** ![](screens/backoffice-privacy-wide.png)
- The AI cost this month against the limit, as a sentence, with "Change the limit in Connections".
- The model in use and whether it runs here or online, and whether names and numbers are hidden first; both
  change in Connections. IBANs and other ID numbers are always hidden.
- "Look inside AI calls": off until someone presses "Record for a day" and confirms in a side sheet that says what is
  kept, where and who can look. While it is on: who turned it on, when it stops, "Stop and delete", and the last
  calls, ten at first. A call opens in a side sheet: what was sent (instructions folded, hidden words marked), what
  came back, and what was hidden and by what. A call of a model on this computer offers "Try the name hiding".
- "How <model> does, the last 30 days": per task its answers, the ones that were not usable or unsure, the usual
  time and the cost.
- "What was sent last": each item unfolds to its time, the kinds of text and how many names and numbers were hidden.
- "What never leaves", then a copy of everything and "Delete everything" (asks twice).

**This installation** ![](screens/backoffice-computer-wide.png)
- Name, address (and, while autodo is open on the tailnet, its `ts.net` address), certificate, version with
  "Check now", four health lines, "Restart autodo" (asks first), and a report for whoever helps.
- While a newer version is out, its row says so, with "What's new" and the update that fits the install: "Update" on the
  computer autodo runs on (then "Waiting for the window…", with "Try again" and "Stop waiting"), "Update tonight" on a
  NAS whose task looks every night (then "Tonight", with "Don't update"), or "Show me how" with the steps. A version that
  didn't start says "Not updated", and that autodo went back.
- Work that failed says what in the same words as on Today, and when. "Show the technical message" opens the raw
  error under it.

**Logbook** ![](screens/backoffice-logbook-wide.png)
- What changed in autodo itself and who did it, by day: settings, connections, logins, backups, and what people did
  by hand with mail, papers and todos. A filter on top picks one kind.
- Backups and calendar fetches that went well are one line a day, with how many there were. One that failed always has
  a line of its own.
- "Show older" adds earlier days. At the foot, "Looking for what I did?" opens Put away.

**Settings** is the last section; see the next screen.

**Your profile** is not a section: it is a page of its own at `/profile`, opened from your menu and from This
installation, in the same plain look with "Back to Today". It holds your name and picture, your look (night
shift, text size and motion, as pills that apply at once), your password, your passkeys, Your phones and Log out.
Your phones lists the phones that get notifications, each with when it last asked for news and Remove, whose sheet says
that a lost phone's passkey has to be removed too. It also has "Add a phone": a sheet with the code the autodo app scans, holding only an address a phone can
reach, or a line on how to open autodo from anywhere when no phone can reach it.

**Groups and rows.** Every list in the Back office and in Your profile is groups of rows: the group's name in mono
capitals above one ink line, a thin line between rows, and no line under the last row.

## 9. Settings
![All settings](screens/settings-all-wide.png) ![Settings as text](screens/settings-text-wide.png)

Every setting, raw: the place to tweak anything. Most settings also have a friendlier home (your look in Your
profile, the language and time format in Regional settings, the AI cost in Connections, trust in What I may do);
Settings lists them all the same. One store, two views of it; a change in one shows everywhere.

- **The table.** Settings opens on it. Every setting, grouped, each with its name, one line of help, its key
  and its control: pills for a choice or a switch, a field otherwise. The rows line up with their group's name
  and line. Search covers names, help and keys. A changed row is marked "Changed · reset"; "Changed only (n)"
  filters to those. A wrong value is refused next to its field, saying what was kept ("This has to be from 2 to
  30. I kept 7."). An area's paper is no setting: it is set in Back office, Areas.
- **Edit as text.** The same settings as `key = value` lines with `#` comments. Every line is checked while
  typing; the number of a wrong line turns red and a box says why, with a suggestion for a misspelled key.
  Save does nothing until every line is valid, then says how many settings change. A line that is left out
  keeps its value.
- Passwords, keys and recovery are not settings. They are under Connections.
- "All settings behind this" on an opened card opens Settings filtered to that thing.

## 10. First run
![First run, hello](screens/firstrun-hello-phone.png) ![First run, the backup question](screens/firstrun-backup-wide.png) ![First run, the first report](screens/firstrun-report-wide.png)

The look at full strength: pink paper, large headlines, one
question per screen. Progress is five dashes on the phone and a list of steps in the blue panel on a wide
screen.

1. **Hello.** What autodo does and what it cannot do, "Five questions, about two minutes."
2. **What shall I call you?** Name and language. Next stays faded until there is a name.
3. **Which mail shall I read?** Pick the provider, sign in there. Can be skipped ("Not now").
4. **Where shall I keep a backup?** Google Drive, Dropbox or Proton Drive; sign in there. Can be skipped.
5. **Where shall I keep your papers?** In the online storage that was just connected for the backup, or in a
   folder on this computer (one field for the path). No advice about backing that folder up.
6. **How much shall I do on my own?** The three levels, "I act when I am sure" picked.
7. **The first report.** Three lines appear one by one, then the weather word and "Open Today →". Without a
   mailbox the word is "Foggy", with "Connect a mailbox first".

## 11. The site, autodo.now
![Home](screens/site-home-wide.png) ![Home on a phone](screens/site-home-phone.png)

The look and the wording of the public site (`site/`). What the site says about releases and how it is built
follow the site's spec (WWW).

- The same look as the app: ink on pink paper, Fraunces and DM Mono bundled, the highlighter for what matters and
  solid ink for the one thing to do now. Night theme follows the visitor's system. No scripts: the Linux/Windows/NAS
  switch is three radio buttons, and one click on a command selects all of it.
- The same voice: autodo speaks as "I", and tells itself as a short story, friendly and a little quirky, about one
  made-up person, Alex.
- **Home** is one page in chapters, top to bottom: "Once upon a pile of envelopes." with a contents page beside it;
  chapters for Today, Mail, Papers, Money and Find or ask, each a short text beside a tilted screen (synthetic,
  with area edges), alternating sides; an ink band "Four things I will never do" with a Never stamp per line;
  "Who I talk to", every connector built today beside a Connections screen; "Moving in", the install command
  with the Linux/Windows/NAS switch (a NAS gets no command but a link to its guide; every choice links to its
  steps in the docs), the newest version and one line from its changelog, beside a terminal;
  "To be continued", the planned features in dashed outlines; the appendix, every `autodo` command and how to
  check the download; "Write the next chapter", a link to GitHub and how to contribute; the footer.
- "To be continued" comes from `site/features.toml`: a feature leaves it once the newest release on either
  channel, a preview included, has it. The changelog line is `[highlights]` there for that version, or else its
  first "New" entry.
- **Before the first stable release** (the `stable` tweak off): a dashed Preview note names the preview, and the
  commands install it from the `next` channel.
- **Changelog** and **Not found**: an introduction on the left, one column of sheets.
- `scripts/site preview` shows the site locally and builds it again on every page load.

## 12. Calendar
Events autodo found in mail and papers, events added by hand, and what is due, one week at a time.

- The header: "Calendar", then previous week, the week as a button ("Week 50 · 7–13 December") that opens a
  small month calendar with week numbers, next week, and "This week" when another week is shown. The week is in
  the address. At the right a plain link "Calendar app link" (an icon on a phone) and "New event".
  From 900px wide the title and those two share the first row and the week has the second; from 1500px wide all
  of it is one row. Nothing moves when "This week" appears.
- Wide: the week fills the window without a page scroll. Seven day columns, today's marked; on top a band
  with what is due (yellow, a clock, no tick box) and all-day events; under it the hours, 08:00 to 20:00, wider
  when an event needs it. Overlapping events sit side by side, each further one indented. A block shows only
  whole lines: a short event is one line, its title, with the time in front where the column has room for both. A
  long title wraps and never runs out of its block. A stay over several
  days (a hotel, a holiday home) is one bar across its days, its title written once.
- Phone: the days stacked as a list, a run of empty days folded into one line; a stay shows on each of its
  days as "Day 2 of 3"; the top row is the same as on Today and the bottom bar shows Calendar as the current tab.
- A Maybe (an event autodo is not sure of) has a dashed edge and Keep and Not right.
- An event opens in the side sheet: in short (the mail's own note, when it gave one), the question for a Maybe, its question from
  Today (a change autodo is unsure of), the todo that goes with it,
  when and where ("Tue 8 to Thu 10 December, 3 days" for a stay), what to have at hand (a booking reference,
  seats, each with Copy, and one link such as "Check in"), where it came from, and Change, Cancel it and Remove; cancelling and removing leave a stamped line with Undo. A cancelled event stays,
  struck through.
- A due todo opens in the side sheet as on Today, with its steps and its done button. A deadline or the end of a
  VAT period opens a short sheet that leads to its place.
- The calendar app link opens a sheet to make (or make anew) the link for a calendar app, with Copy, or turn it
  off. Below it, a switch "Also for Proton or Google Calendar": off, it says which data their servers will hold.
  Turning it on the first time asks for a Tailscale auth key, with a link to the article on how to make one
  (autodo.now/docs/calendar-feed). On, it says it is starting until Tailscale is up, then shows the public link
  with Copy, where to paste it, and a second switch "Show only "autodo" as the title". A problem (the key was
  refused, Funnel isn't allowed) shows in words with the same article. The kept key can be changed or removed
  on Connections, in the "Tailscale" group, whose "Calendar feed" row has Pause, which takes the public feed off the internet for everyone and
  Turn on again puts it back with the same links. While paused, the sheet says so instead of the public link.

## 13. The Android app
The app shows your autodo's own screens. Its own few screens, in the same paper, ink and type, are drawn on the
board "The Android app":
- **Connect to your autodo.** Scan the code from Add a phone (in Your profile), or type the address. Only
  `https`; a certificate the phone doesn't trust is refused unless the scanned code named it. Then Log in.
- **I can't reach autodo.** The host name, a hint about Tailscale and the computer autodo runs on, Try again and
  Change the address.
- **Put this in Papers?** A file shared to autodo from another app, with Put it in and Cancel; then "In the
  Inbox". Shared text opens Find or ask with that text.
- **Opening a paper.** "Open the original" opens the file in the phone's own app for it; Back returns to autodo.
- **The phone's bars.** The status bar has the page's paper behind it, the navigation bar the colour of the bar
  with the places.
- **This phone.** The address with Change, Notifications with Turn on or Turn off and when autodo last answered, who is
  logged in with Log out, and the versions. Opened from your
  menu, only inside the app.
- **Notifications** say only how many things need you, or that autodo is locked after a restart: never names,
  amounts or subjects, since they show on the lock screen. Android asks once, after the first login, whether autodo may
  send them; until then they are off.

## What the prototype does not decide
- The Dutch wording, including the weather words. Check them with the owner.
- The real list of kinds of action and which of them count as "less sure". The prototype's list is an example.
- The real list of settings. The prototype has 24 made-up ones.
- "Earlier" and "and N more" lists, "Put it somewhere else" on a payment, "Fix it" and "Not right? Tell me" are shown as
  links that lead nowhere.
