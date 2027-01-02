# Changelog

What changed in each autodo release, written for the people who use it. Newest first.

## 1.7.3 (2027-01-02)

### Better
- When something I do on my own fails, This installation now says what in plain words and in your language. The technical message is behind a button.

### Fixed
- Put away now says which bank new payments came from and how many there were, or which bank statement was read in, instead of "Read in the bank statement something". Its count of matched payments no longer includes bank fetches.
- A new todo's title no longer repeats its due date, so Today says each date once.
- A mail with a list of things to do for one purpose, such as security checks for one account, now becomes one todo with steps instead of several todos.

## 1.7.2 (2026-12-31)

### Better
- When you archive or delete a mail in your own mail app, autodo now puts it away too, and moving it back to your inbox puts it back under For reading. A todo made from the mail stays until you close it.

### Fixed
- Payments from your bank now come in even when they don't add up to its balance; the account in Money says how much it is off. If your bank adds interest to the balance without a payment, I ask you once on Today and then count it as income, one line a month.
- On a phone, payments with a long name no longer run past the right margin in Money.

## 1.7.1 (2026-12-29)

### Better
- A todo's card is calmer: press anywhere on it to open it. "Not needed" is on the opened todo. On a phone the find field now lines up with your picture.
- Mail you still have to read now stays in your mailbox's inbox. It moves to the archive when you put it away in autodo or finish its last todo, and Undo brings it back. Newsletters and other mail you don't need go straight to the archive with a Noise label, instead of to a separate folder.
- When nothing needs you, Today says so once instead of twice.

### Fixed
- Card payments that all read "Card transaction of … issued by" now show the shop you paid, also the ones already imported. They are no longer counted together as if they went to one payee.

## 1.7.0 (2026-12-28)

### New
- autodo now reads the calendar file that comes with an invitation or booking, so the appointment lands at exactly the right time. When the organiser moves or cancels it, the event on your Calendar follows.
- Money now knows savings and investment accounts, also those without an IBAN. It shows the interest or how much an investment is up, and counts moves between your own accounts as neither spending nor income. You can add an account your bank doesn't pass on yourself.
- You can connect Trading 212 with a read-only key. Money then shows what your investments are worth, what you put in and your dividends, and fetches them every night. Giving a connection a new key now keeps its accounts and areas, for Revolut Business too.

### Better
- Papers shows only folders that hold a paper. The first folders of a new area now take over the names your other areas already use.
- On a phone, the find field now sits at the top of the page, next to your picture, and the coloured dot at its start switches areas. The row makes room as you scroll down and is back as soon as you scroll up. With a keyboard, Tab now passes the find field; Find opens once you type.
- autodo only asks about a new rule when it is sure of it, and a question no longer mixes English and Dutch. "Not now" takes the place of "No" there: the question goes away and autodo learns nothing from it.
- A todo that doesn't apply to you can now be closed with "Not needed", right beside its done button. autodo also no longer makes a todo of a reminder to cancel "if you can't come"; the appointment just goes on your calendar.

### Fixed
- The installed app's icon no longer has dark, jagged corners in the Windows taskbar. Your browser may ask to update the app's icon.
- When a bank gives no accounts, autodo now says why instead of adding an empty connection. The one-time setup now tells you to link your accounts at Enable Banking.
- Folders on Papers are all the same height, with names you can read. The list of payments no longer jumps when you open another one, "What happened" says that autodo fetched a payment, and the field for a monthly limit can be seen again.
- On a phone, "Put it away" on a mail no longer shows through the bar at the bottom.
- On a phone, a Back office page no longer scrolls sideways when a stamp such as "Up to date" or "Saved" appears.

## 1.6.0 (2026-12-27)

### New
- You can give a subscription another name, and its payments show it too. An opened payment is calmer: its category is one button, and In short tells you when it comes back or what you paid them before. You can always filter In and out by category, also for payments that aren't sorted yet.
- Each mail under For reading has "Put it away" on its card, so you can put it away without opening it.
- You can now update me from the web interface: a new version shows on Today, with an Update button on the computer I run on. On a Synology NAS you press Update tonight, after adding one task to DSM.

### Better
- A todo's buttons fit what it asks. "New subscription: … Keep it?" now has "Keep it" and "I'll cancel it", and the second one turns it into a todo to cancel. Renewing a passport, comparing offers and following up a mail have their own words too, in place of "Show me how" and "It's done".
- "Improve this" is tidier. A paper moves to another folder or to another area with its own link, and you change a payment's category there too. On a todo, "Do it like this from now on" is gone: it did nothing for the todo you were looking at.
- Buttons such as "It's done", "Later" and "Undo" now show the moment you press them that they are working on it, and stay that way until it is done.
- "What happened" is easier to read. Steps are grouped by day, and they name the folder, label and area. When autodo asked you something about a mail, it now shows your answer as yours.
- A todo from a mail now says when and where to do it, and has the values you need to copy, such as an amount or a payment reference. autodo only shows values that are really in the mail.

### Fixed
- Choosing an account in Money no longer ends in an error page when one of your accounts comes from a bank connection.
- The one-time setup for a bank no longer scrolls sideways when autodo's own web address is long. The address breaks onto the next line.
- On a slow computer such as a NAS, making your mail and papers searchable by meaning now gets done instead of starting over every five minutes. It works in short turns, so the processor gets a rest.
- After a restart, logging in with a passkey no longer makes Today say that autodo can't reach the place your data is stored while nothing is wrong.
- Some mails, such as calendar bookings, opened without their text; they now show it, also the ones you already have. An appointment in a mail that names a time zone lands at the right time, and the Calendar shows every event in the time zone you have set.
- An appointment in a mail no longer goes missing without a word. A mail that seems to need you but got no todo now stays under For reading until you put it away, also older ones. "Make a todo from this" puts the appointment in your calendar too.
- Open in Proton Mail finds the mail again: it lists just that mail, and one more click opens it in its conversation. Answering now goes to the mail in Proton Mail or Gmail too, where a reply keeps the quote and the conversation.
- Choosing your picture on Your profile no longer ends in an error page.
- Payments now show who you really paid, read from the bank's description: the shop for a card payment, and the company behind a payment service such as Buckaroo. Card payments no longer end up in Between your accounts by mistake. Payments and subscriptions you already have are corrected by the next day.
- When autodo is in Dutch, todos and questions about subscriptions, contracts, ID papers and bank connections are in Dutch too. Ones you already have keep their English text.
- Connecting a bank now finishes when your bank sends you back to autodo. It used to show a login error, even when you were logged in. Signing in with OpenRouter is fixed in the same way.
- Adding a bank account no longer makes a todo for every subscription that was already running. You only get one when a subscription starts later.

## 1.5.3 (2026-12-26)

### Better
- The Android app links to the privacy policy, on the first screen and on This phone.
- Going from one screen to another is smooth and starts the moment you press, and a screen you come back to is there at once.
- A todo, mail, paper, event or payment now ends in one quiet block: Improve this, now with "Don't make todos like this" in it, then What happened, which stays closed until you open it. "How to do it" no longer repeats that I never send, pay or sign anything. That is still true.
- Backups are now made every hour, and only when something changed, which is lighter on a NAS. You can choose how often under Settings in the Back office. "Made a backup." now shows only when a backup was really made.
- On a phone, the bottom bar now has a Calendar tab. Today and Calendar are words; Mail, Papers and Money are icons.
- "Improve this" is simpler on a todo, and mails, papers and subscriptions have it too: move, remove or say what I got wrong. Which mail becomes a todo is now set per area in the Back office, under Areas.
- After an update or a restart I come back on your tailnet by myself, still locked. So you can log in from your phone when you're away from home, and I carry on from there.
- Everything I did for you is now in one list, Put away, with a filter for what I did without asking and after asking. What changed in autodo itself, such as settings, logins and backups, moved to a new Logbook in the Back office.

### Fixed
- Put away now counts only what was done since yesterday where it says so, instead of everything ever put away. There and on Today, each mail counts once, and todos no longer count as mails.
- Marking a mail's todo as done no longer shows a second To do section that says there was nothing to do.

## 1.5.2 (2026-12-25)

### Better
- The Android app now tells Android's web view to send Google no usage reports and no page checks, and autodo.now has a privacy policy.

### Fixed
- Passkeys work in the Android app installed from Google Play.

## 1.5.1 (2026-12-25)

### Better
- Moving around the app is more playful. Another place lands like a new sheet on a pile, another area spreads its colour like ink, and the Back office is on the back of the page. A mail, paper or todo now grows out of the row you press.
- "Hide names first" now leaves ordinary words alone, so an online AI service gets readable text. Names, addresses, email addresses and amounts are still hidden. A name in lower case is hidden only when autodo already knows it.

### Fixed
- "Tomorrow" on a todo is now "Later". It opens "Tomorrow", "In three days" and "Next week", so on a phone the choices stay open until you pick one.
- Answering "Which kind of mail is this?" with "Nothing, put it away" now closes the mail and says it was put away, with Undo, instead of saying the mail can't be found.

## 1.5.0 (2026-12-24)

### New
- The Android app can tell you when something needs you, or when autodo waits to be unlocked. A notification never says what it is about. Your profile lists the phones that get them, and you can remove a lost one there.

### Better
- autodo's container now runs without any special system privileges, so a flaw in one of its parts can do less harm. An installed autodo gets this with its next upgrade.
- If you give autodo both CAMT.053 and MT940 files for the same bank account, it now recognises the payments that are in both and keeps each one once. When only one of the files names the other party's account number, that payment can still show up twice.

### Fixed
- When autodo asks to do something from now on, it no longer mistakes your answer about a mail's area for something else, it names the area the rule is for, and it asks in your language.
- Two autodo installs on one computer, opened on the same name at different ports, no longer log each other out.

## 1.4.0 (2026-12-23)

### New
- You can now look inside AI calls. Record for a day in Privacy to see what was sent, what came back and which names were hidden; the text stays in memory only and is deleted after 24 hours. Privacy also shows how your AI model does per task.
- A todo's steps now have buttons: open the site, copy a code, call a number, write a mail or open a paper. autodo takes them from the mail itself and tells you when a link goes to another site than the sender's.

### Better
- One word for one thing, in English and Dutch: what I'm done with is always "put away", and a thing to do is always a "todo". Buttons say "Save", "Go on" or "Close" instead of "Done", and an area has a colour instead of a "paper".
- A to-do opened from a mail, a paper or an event has a calmer top: one short "Back to the mail" above its title, instead of the mail's whole subject under it.

### Fixed
- In Dutch, what autodo put away is now called "opgeborgen" everywhere, and the same button has the same name on every screen. An opened mail names the mailbox folder it was moved to, instead of "completed".
- The Inbox folder in your papers folder is there from the start. Files you put in it go to your main area when I cannot tell where they belong, unless you choose another area in Settings.
- A mail is put away by itself once its todos are done. Mail for reading no longer goes back to For reading first.
- The whole app looked over on phone and desktop, day and night: folders line up, to-do cards stand out in the side sheet, short and long events fit their block in the Calendar, tabs show that they go on, and text, links and buttons line up on every page.

## 1.3.2 (2026-12-23)

### Better
- "Open the original" on a paper now opens it in a new tab, under its own name. Passkeys work in the autodo app for Android, which is still being tested.

### Fixed
- The Calendar's header is calmer on smaller desktop windows: the title and the buttons share one row, the week has its own, and nothing jumps when you look at another week.
- When you ask me something, I no longer try to use tools that don't exist and then give up. I look with the ones I have.
- In the dark theme, a page that fits the window no longer gets a scrollbar when you look at one area. The Calendar's week also fits the window again with large text.
- The Back office on a phone no longer shows a second line right under its header.
- Small fixes to the look: on a phone with one area your picture no longer takes a row of its own, "Add a paper" keeps its words together, "Back to Today" is on the left like every other way back, and "On Today from" and the buttons that add something look the same everywhere.

### Heads-up
- The calendar link for Proton or Google Calendar works in Proton Calendar now: it has its own address, without a port number. Make a new link in the Calendar and use it in place of the old one. Your Tailscale key must be a reusable one.

## 1.3.1 (2026-12-22)

### Better
- The guide for a Synology NAS starts with the services you want. Ollama, for searching by meaning, is part of the default setup, Proton Bridge is optional, and the steps and the project file follow your choice.

### Fixed
- Proton Drive now works on a NAS with a processor without AVX, such as the Synology DS224+.

## 1.3.0 (2026-12-21)

### New
- Your profile has Add a phone: a code that connects the autodo app for Android to your own autodo, with its address and, at home, its certificate. The app itself comes to Google Play in a later release.

### Better
- Ollama in its own container next to autodo, as on a NAS, is now found by Look for it, so searching by meaning can run on the NAS itself. The NAS guide shows how to set it up.
- When I learn a rule from what you did, the question on Today now says in plain words what I would do from now on and what each answer does. I only ask when you did something more than once. Mail now goes by the names on the Mail page everywhere: Needs you, For reading and put away.
- When autodo asks you something on Today, the same question is now on top of the mail, paper, event or payment it is about, so you can answer it there. An opened event also shows the todo that goes with it.

### Fixed
- Google Drive is no longer offered while it can't be used yet. When Proton Drive's sign-in can't run on your computer, for example on a NAS whose processor is too old for it, autodo now says so instead of asking you to try again.
- Words you type right after pressing the find field are always searched. Before, the first keys could show in the field while Find stayed empty.
- A mail whose todo comes up later no longer says it is on Today. Its row and the opened mail now say from which day the todo is on Today, and the opened mail shows that todo, so you can do it early.
- On a phone with a single area, your picture is back at the top right and its menu opens on the screen instead of off its left edge.
- "Check again" on a problem card about a failed task, such as reading your new mail, now runs that task again right away, so the card goes once the problem is solved.
- Tailscale in autodo comes online again, so "Open on your tailnet" and the public calendar feed connect.

## 1.2.1 (2026-12-18)

### Better
- The Proton Bridge choice now also finds Bridge running in its own container next to autodo, as on a NAS. A mailbox that can't be reached says why, for example that its server name wasn't found.
- "Look at the mail" on a card on Today opens the mail right there, beside your cards, instead of taking you to Mail.
- Where something is and what happened to it are now one quiet section at the end of every side sheet, with Move and Put it back where they were. Subscriptions show their history too, and days in it read as days.

### Fixed
- When autodo isn't sure enough about a mail, the reason on its card is now in your language and in plain words, instead of an English line that named a category.
- A reminder or a second confirmation of an appointment no longer puts it on the Calendar twice. The mail is added to the event that is already there.

### Heads-up
- autodo can now open on your own Tailscale network, so your phone and laptop reach it from anywhere, with your login. Turn on "Open on your tailnet" in Settings. The public calendar feed moved to port 8443: paste its new link into Proton or Google Calendar once.

## 1.2.0 (2026-12-17)

### New
- An opened mail for reading now has "Always put mail like this away". autodo puts it away and does the same with mail like it from then on. Undo takes it all back.

### Better
- The public calendar feed for Proton or Google Calendar is harder to misuse from the internet: made-up links cost it nothing, slow or crowding visitors are cut off, and Tailscale publishes nothing but the feed.

## 1.1.0 (2026-12-17)

### New
- Connect your bank, and autodo fetches your payments every night: most banks in Europe through one sign-in, and Revolut Business with a read-only key. autodo can only look, checks each fetch against your bank's balance, and reminds you two weeks before the bank's 180-day permission ends.
- Every opened mail, paper, todo, calendar event and payment now ends with "What happened": its story, newest first. You see who did what and why, which steps I learned from your corrections, and you can put one of my steps back right there.
- Changes you make in your papers folder in Proton Drive, Google Drive or on your computer now come back into Papers: moves, renames, edits, removals and new files, each with Put it back in What I did. Business records that must still be kept are put back. On Google Drive, files you add yourself can't be seen.
- In Mail, For reading has a button that puts away every mail in the list at once. One Undo brings them all back.
- An opened mail or paper now shows the calendar events autodo made from it, under "In Calendar". You can keep or drop a Maybe right there, and press an event to see it in its week.

### Better
- Putting a mail away now asks once on Today, instead of a separate card for labelling it, marking it read and moving it. The reasons on these cards are plain words in your language.
- The reasons on Today's cards for money, papers, deadlines, warranties and subscriptions are now plain words in your own language, like the ones on mail cards.
- A question on Today about a mail now has a link to that mail, so you can read it before you answer.

### Fixed
- A mail opened from Find now looks like every other side sheet: its one-line summary in In short instead of the start of the mail itself, its facts in a box, and Open in Mail with room around it. Long text no longer runs out of the sheet.
- Setting up a new computer is smoother: the screen turns Dutch as soon as you pick Nederlands, the language is asked only once, the recovery key copies as one line, Proton Mail Bridge connects once you trust its own certificate, the AI question picks a cheap model as a good start, the papers folder command brings you back after the restart, and you can open Today without a mailbox.
- A paper the AI read unsurely now still goes to the folder it picked, instead of Unsorted. Long folder names no longer run out of their tile, and Unsorted is shown in Dutch as Ongesorteerd.
- When tidying your mailbox fails, the mail check now says what the mail server answered, not only how many actions failed.
- This installation now says when a job that went wrong last ran and what went wrong, instead of pointing to a list that didn't have it. The receipt no longer calls a backup made during the day "the nightly backup".
- A mail with logos in its text no longer becomes several papers: only its text, or its real attachments, are filed.
- While your calendar feed is public, autodo no longer slows down every page, and Proton Drive no longer fails for a moment when a busy page loads.

## 1.0.0 (2026-12-16)

### New
- Money puts every payment in a category and says what went out this month, with a filter beside In and out to show one category. Set a monthly limit per category, shown only on Money, and change a payment's category, also to a new one of your own. On a phone, Comes back starts folded.
- A Calendar, right below Today: the events autodo finds in your mail and papers, events you add yourself, and what is due, one week at a time. Today lists today's events, and your calendar app gets them too.
- The calendar for Proton or Google Calendar goes on the internet by itself: paste a Tailscale auth key the first time you turn it on, and autodo runs Tailscale inside its container and shows the public link once it is up. Change or remove the key in Connections. The health check says why the link can't be reached, with a link to the article on how to set it up.
- In chat, you can now ask the assistant to find a person or thing by name, and to note or forget a fact about it. Removing a fact can be undone from the briefing. Replies use plain language, and hidden names no longer show up as codes such as CAR_1.
- You can now use your data from cloud storage on another computer, or restore a lost one with your recovery key, right in setup. Computers that share the data take turns: one makes changes while the others show it read-only, and you can hand over, take over or pick between two versions on the Cloud storage page.
- Cloud storage now has its own place in Connections: connect Proton Drive and Google Drive side by side, disconnect one, and choose which one the backup goes to. Signing in no longer leaves the page waiting while the connection is set up.
- In Money, you can confirm or turn down the paper autodo thinks a payment belongs to, right on the payment's row, and link a paper to a payment yourself from its sheet. Every press can be undone.
- Pick one AI model for all my work, on this computer or online, in Connections. Connect OpenRouter by signing in, Anthropic or OpenAI with a guided key, or LM Studio and Ollama found here. Names are now hidden on this computer before anything goes online, without a local AI.
- Documents now live in folders per area: the assistant suggests a first set, files into them and can add a folder, and you can rearrange them. Scans and photos are read on your own computer, a new contract or policy replaces the one it renews, and invoices, receipts and statements are kept for seven years.
- autodo now speaks Dutch. Choose Nederlands or English when you set it up, or later under Settings › Name and home network: every page, date and amount follows it, and the assistant writes its replies, todos and suggestions in that language.
- A file inbox for letters, scans, contracts, receipts and bank statements that don't come by mail. Upload them on the new File inbox page, or with Proton Drive drop them in the inbox folder. autodo picks the right area, files documents and imports statements, and then moves the files to an archive folder.
- Asking in Find or ask now feels like a chat: you see each step while the answer is worked out, can open what the model was thinking, stop an answer, and ask on underneath it. The first-use interview is gone.
- Pause the calendar for Proton or Google Calendar for everyone from Connections, and turn it on again later: the key and everyone's links stay the same.
- Net worth can now show one total in a currency you choose, converted with the European Central Bank's daily reference rates. Switch exchange rates on under Connections; until you do, nothing is fetched and totals stay per currency. Each converted total names the rates and dates it used.
- Install autodo with one command on Linux or in WSL2, and keep it up to date with the autodo launcher. Before each upgrade your data is copied, and if the new version doesn't start, autodo goes back to the previous one on its own.
- autodo now knows when a passport, ID card or driving licence runs out and puts a card on Today four months before. Add one under a person in What I know, or file a scan of a passport or ID card: autodo reads the date on this computer, without an AI, and keeps the number hidden.
- Papers now shows the files from your Inbox folder that need a look: one I couldn't add, one waiting for the AI model, or one whose area I wasn't sure of. For that last one, answer "Yes" or move it to another area in one press, with Undo.
- Install autodo as an app on your computer: Chrome and Edge show an install icon in the address bar, and Safari on a Mac offers Add to Dock. autodo then opens in its own window with its own icon. Your browser needs to trust autodo's certificate first.
- The new autodo lan on command lets your phone and other devices at home reach autodo without installing it again, and autodo lan off makes it reachable from this computer only. The autodo status command shows which one is set.
- The new autodo token command prints the setup token again, so you don't have to look for it in the log. The setup pages now point to it.
- On Windows, autodo now installs with one PowerShell command and runs in WSL's own containers, with no Docker Desktop and no administrator rights. Choosing Proton Bridge, Ollama or LM Studio now finds them on your computer by itself, so you no longer type a host name or follow a guide.
- A ledger for your bank accounts: import the statement files your bank lets you download (CAMT.053), or let the assistant import those that arrive by mail. Each account belongs to one area, importing a file twice never doubles anything, and every transaction shows the file it came from.
- The ledger also reads MT940 statement files, the text format most banks still offer next to CAMT.053, by upload or attached to mail. Use one format per account: the same payment in both formats is imported twice.
- Screens now keep up by themselves: a new todo, mail that came in, a problem the checks find or a change made in another tab shows up without reloading the page.
- When autodo is not sure which area a mail belongs to, it asks you on Today and on the mail, with the areas as buttons in their colours. Another area moves the mail with its paper and todos, and Undo puts it back.
- Bookings in your mail become proper Calendar events: a hotel stay is one bar across its days ("Day 2 of 3" on Today), and a flight, train, ticket or parcel keeps its booking reference, seats and check-in link at hand, each with Copy. None of it goes into the calendar feed. A bill or receipt that is only in the mail's text is now filed on Papers too.
- A mailbox's "Change" in Connections opens its details: change the sign-in, trust a self-signed certificate such as Proton Bridge's, turn on "Tidy this mailbox" and set how it tidies, and bring in older mail after counting it. The web mail link follows the mailbox's preset and is no longer a setting.
- The Back office has an Areas section: add an area, rename it, say what it is about (earlier versions are kept), pick its paper from colour swatches, make it the default, and remove an area that holds nothing. An area's paper is no longer in Settings.
- You can move a mail or a paper to another area from where it is opened. A mail takes its papers and its open todo along, and autodo learns where mail like it belongs. Undo puts it all back.
- A new Net worth page shows what you own and what you owe on any date, per area. It combines your bank balances with values you record for savings, investments, property, loans and pensions. Totals are per currency, and pensions are shown separately with their expected yearly payout.
- An opened paper can now be moved to another folder, a subfolder or a new folder, and removed, each with Undo. Bills, receipts and statements say until when they are kept instead. Folders are made by filing, and one left empty goes away by itself.
- Choose where your papers are kept as ordinary files: in any connected cloud storage, in a folder on your computer, or only in autodo, and rename the cloud folder. The Inbox folder now lives with your papers, not inside the locked backup.
- Log in with a passkey: your fingerprint, your face or the screen lock is enough, with no name and no password to type. autodo offers to add one when you set it up and after a password login, and your password stays as the backup. The Back office has a new section, Your profile, for your name, your picture, your password and your passkeys; "This computer" is now called "This installation".
- Proton Calendar and Google Calendar can subscribe to your calendar: turn on "Also for Proton or Google Calendar" under Calendar app link. You can show only "autodo" as the title there.
- Bank transactions are now matched to the invoices and receipts they pay. A clear match is linked on its own, and you can confirm or dismiss the rest on the new Match payments page under the ledger. Each invoice shows whether it's open, partly paid or paid, and you can filter documents on open ones.
- autodo can tell you on Home when a newer release is out. Setup asks first, and you can switch it off or follow release candidates under Name and home network. It only asks autodo.now which version is newest and sends nothing about you.
- autodo now has version numbers and signed releases. After an upgrade, a short What's new panel on Home tells you what changed, and the full list is one click away from the version in the sidebar.
- Search across everything: find documents (including the text in their files), todos, deadlines, facts and people and things from the quick jump, filter by kind, area or person or thing, and the assistant can now find what you filed before. Add an embedding model to search by meaning too; it stays on this computer unless you choose otherwise.
- Search now also finds your mail (including its text and attachment names), what the assistant did and why, and your own earlier conversations. The assistant can find them in chat too.
- Connections says who makes the changes once another computer uses the same data. From there you can ask to take over, hand over, take over from a computer that went quiet, and choose one of two versions. A cloud service's sheet can also put other autodo data from that account on this computer.
- You can steer which mail becomes a todo. On a todo from a mail, "Don't make todos like this" drops it and teaches autodo to skip mail like it, next to "Improve this" (the new name for "Change how this works"). An opened mail without a todo offers "Make a todo from this", and autodo writes the todo for you.
- Money now finds what comes back: subscriptions and other plans you pay every month, quarter or year. It says what they cost per month, asks when one goes up, adds a todo for a new one and before the last day to cancel a yearly plan, and lets you say "Not a subscription" or "It has stopped". Pick an account above In and out to see only its payments.
- When what autodo knows about an area grows too long to send to the AI whole, it writes a short summary each night and sends that instead, so nothing is quietly left out. What I know shows the summary on top of Facts, with what it's made from. Sorting incoming mail and papers into areas also shares its room by need, so a small area leaves more for a large one.
- Todos can repeat and remind you as many days ahead as you like. Dates such as a contract's end date are now deadlines on their own page, and each one gets a todo when it comes up. You can follow your todos and deadlines in your calendar app with a private feed, or download them for import.
- Each area has a new How it sorts page: set how sure the assistant must be before it marks mail as action or noise, correct recent items, and preview the effect before saving. Your corrections now count on the very next mail. By default fewer mails are marked action or noise, and Eager keeps the old behaviour.
- autodo.now has docs now: plain steps for mail, AI, backups, the calendar feed and more. Where a setup step needs you, the app links straight to the right step.
- Energy, phone and internet contracts now sit on their plan in Money, with their fixed term, notice and what comes after, and "Change the contract" to correct them. A "Compare offers" todo comes 60 days before the fixed term ends, and once a year for energy that runs on. A phone contract gets a todo 30 days before the phone is paid off.
- autodo now prepares your VAT (BTW) return for an area that enables the vat module, from its invoices, receipts and bank transactions, with an explanation of every box and a CSV for your administrator. It never files the return; you check it and file it yourself.
- Mail you sent that asks something now waits in a new Mail folder, Waiting, until an answer comes in. With no answer after 5 days, a todo to follow up comes on Today; "They answered" and "No answer needed" end the wait yourself. Settings has one row to pick the days or turn it off.
- A receipt or invoice for something that lasts, from € 50, now gives that thing a warranty in What I know: the day it was bought and until when it is covered, 2 years by law unless the paper says longer. The opened receipt says how long, Find answers "is it still under warranty?", and Change on the thing sets other dates. Manuals are a kind of paper too and join the thing they are about.
- autodo has a website at autodo.now, with the install command, what each release does and a changelog written for you.

### Better
- Todo cards on Today open first, with "It's done" next to them, and an opened todo always shows how to do it, read from the mail and what autodo knows. "Change how this works" on a todo from a mail offers its choices right on the card, each with Undo. An opened mail's "Go to todo" opens that card on Today.
- In Connections you can now change a mailbox or AI model, keep a copy in the cloud when your data is only on this computer, and try again when the last copy failed. An empty Bank group says how statements come in.
- In Dutch, you can type amounts and prices with a decimal comma, such as 1.234,56, and fields that show an amount show it the Dutch way.
- After a restart, autodo knows sooner which computer makes the changes when you share your data through cloud storage: it no longer downloads the descriptions of saved copies it has read before.
- In Find or ask, the mails, papers and payments an answer used now open beside the chat, so the conversation stays in view. Clicking the find field opens Find at once, with your recent chats to pick up again (Show all lists every one) and things to try.
- Buttons that act are solid ink and buttons that open something have an ink edge, so a highlighted phrase never looks like a button. The highlighter is a marker stroke that no longer covers the line above, turns pink on butter paper, and is calmer at night.
- If cosign is installed, the autodo launcher now checks that an image was signed by autodo's release workflow before it installs or upgrades, and stops if it wasn't. Without cosign, nothing changes.
- Night shift, text size, motion and language change the page as soon as you pick them, and "Text is large" and "Things move when they change: off" now take effect. Cards fold away with their stamp when you finish them, and buttons, links and rows show when you can press them.
- A todo now shows the mail it came from, and an opened mail shows all its todos, which you can do right there. Which kind of mail it is, you answer on the mail itself. You can also put a todo off for three days.
- Mail now makes todos only for clear requests by default, at most two per mail, and you can change that per area under How it sorts. When you dismiss a todo you can say why, and dismissing one as not something to do teaches the assistant straight away.
- An opened paper now starts with a short summary drawn as the paper itself. Tap the amount, date or sender to correct it, and do its todos right there. A payment that needs your answer asks its question on the payment.
- You choose where your papers and the backup live in Proton Drive or Google Drive: "Change the folder" on their rows takes a path from the top of the drive, folders in folders too, and moves everything there. Papers now start in "autodo papers" at the top. Setting up another computer finds a backup moved on Proton Drive by its folder.
- An opened mail is now easy to read: links show their own words instead of long addresses, "In short" only shows when autodo wrote a summary, and a mail from Proton Mail or Gmail has a link that opens it there. On a wide screen, mail and papers open in a wider sheet.
- When autodo sorts incoming mail and files into your areas, it now also looks at the people, places and things each area looks after. A letter that only names one of them, such as a property, lands in the area that holds it. Names are still replaced with placeholders before anything goes to a cloud model.
- Your picture now shows next to your name in the sidebar and on the menu button on a phone, and the menu there opens Your profile.
- Settings is now simply every setting in one table. Your look moved to Your profile, what AI may cost to Connections, and the language to a new Regional settings section, where you can also choose a 12-hour clock.
- Home and System status now show each problem once. A failing sync is one warning with one fix instead of five or six copies, checks that fail for the same reason point to it, and long error messages are shortened with the full text a click away.
- In What I know you can change a fact or rule, put two people or things together with Undo, move them to another area, or say "Not the same". Rules also list the examples autodo learned from what you did. The per-area sliders, pins and marking facts sensitive by hand are gone.
- Areas are called areas everywhere now, and their pages moved to /areas, so update any bookmark to an area. Home asks you to review an action that can't be undone on its own page before you approve it. The Assistant page links to your conversations.

### Fixed
- Filed documents in currencies without cents, such as yen, or with three decimals, such as the Kuwaiti dinar, now get the right amount. An amount with more decimals than its currency allows, or an unknown currency, is no longer stored: the document is marked for review instead.
- The changes on This computer and the questions about what I could do on Today are now in your language.
- A problem on Today now says what stopped and what to do next, in your language. Check again shows that it is checking, and This computer opens at once while its checks run.
- The find field no longer jumps when you click it. It stays where it is while the page you were on slides away and Find comes in.
- The calendar for Proton or Google Calendar now opens over HTTPS: Tailscale may fetch the link's certificate from Let's Encrypt, which autodo blocked before.
- Your theme and text size stay as you set them after you reload the page.
- On Windows, the PowerShell window you install autodo from now stays open when the installer finishes or fails, so you can read its output, such as the setup token or what went wrong.
- On Windows, the autodo command now works in PowerShell with the default execution policy, which used to refuse it. Running the installer again when autodo is already installed now updates the launcher and finishes without an error, so it also repairs an earlier install.
- When autodo itself fails while you log in, the login screen now says so, instead of telling you your name, password or passkey was wrong.
- The Back office opens again when there is no area yet, and says so instead of failing.
- Today no longer warns that a backup stopped working when the old backup job, which autodo replaced with copies to your cloud storage, once failed. Only the work autodo still does can show up as a problem.
- A paper that is a web page, a drawing or a script, for example one that came with a mail, is now only downloaded instead of opened inside autodo, so it can never run anything in the app.
- An opened paper shows the paper itself again, and amounts and dates in English read the usual way, such as "€2,420.00" and "December 8, 2026".
- Papers no longer all land in Unsorted when an area has no folders yet: filing starts a fitting folder at the top.
- Adding a passkey, or logging in with one, no longer fails with "refused" when autodo is opened through a proxy, such as the frontend's dev server, at a different port or over plain HTTP on localhost.
- Proton Drive sync works again: autodo now allows Proton's storage servers in Frankfurt and Zurich. If Proton Drive needs a storage server autodo doesn't allow yet, the error now names it instead of showing a long technical trace.
- The notes of a test release now list only what is new since the one before, instead of repeating earlier items. A stable release still lists everything since the previous stable one.
- A Dutch autodo now speaks Dutch in the places it still spoke English: the checks on This computer, two kinds of question on Today, the VAT period and renewal dates in the outlook, a paper's kind, where a mail was put, and the notes in Settings as text.
- The setup pages now tell you to use the autodo logs command to find the setup token, instead of a Docker command that only fits some installations.
- While the public calendar feed is on, other devices on your tailnet can no longer open autodo through the feed's Tailscale; only the feed itself is published.
- Today shows right after you log in. It used to wait for the health checks first, which took up to half a minute with cloud storage connected; the checks now start as you log in, and any problem they find shows up on Today moments later.
- VAT amounts read from an invoice in a currency without cents, or with three decimals, now match the invoice's total instead of being off by a factor of 100 or 10.

### Heads-up
- autodo's own certificate now only vouches for local names, so a copied key can't stand in for another website. Trust the certificate again on each device once. A host name that isn't local makes a new certificate.
- Areas are now a simple list instead of a tree. A new autodo starts with one area, Household, which you can rename, and anything you make without picking an area goes there. Each area keeps its own settings.
- The monthly restore drill is gone, for now. autodo no longer downloads your cloud copy to test it, and Home and System status no longer warn about drills. Syncing to cloud storage and its warnings stay as they were.
- Backups now go to your own Proton Drive or Google Drive: connect it under Settings, Cloud storage, and autodo keeps an encrypted copy there, synced every 15 minutes. The backup folder, its old backups and the launcher's --backup option are gone.
- autodo has a new look: Today, Mail, Papers, Money and Find or ask, with the Back office and Settings in your menu. Some screens of the old look are not back yet, such as the VAT return, reconciliation and net worth; what they did is kept.
