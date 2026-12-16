# Changelog

What changed in each autodo release, written for the people who use it. Newest first.

## 1.0.0-rc.9 (2026-12-16)

### New
- Money puts every payment in a category and says what went out this month, with a filter beside In and out to show one category. Set a monthly limit per category, shown only on Money, and change a payment's category, also to a new one of your own. On a phone, Comes back starts folded.
- A Calendar, right below Today: the events autodo finds in your mail and papers, events you add yourself, and what is due, one week at a time. Today lists today's events, and your calendar app gets them too.
- The calendar for Proton or Google Calendar goes on the internet by itself: paste a Tailscale auth key the first time you turn it on, and autodo runs Tailscale inside its container and shows the public link once it is up. Change or remove the key in Connections. The health check says why the link can't be reached, with a link to the article on how to set it up.
- In Money, you can confirm or turn down the paper autodo thinks a payment belongs to, right on the payment's row, and link a paper to a payment yourself from its sheet. Every press can be undone.
- Asking in Find or ask now feels like a chat: you see each step while the answer is worked out, can open what the model was thinking, stop an answer, and ask on underneath it. The first-use interview is gone.
- Pause the calendar for Proton or Google Calendar for everyone from Connections, and turn it on again later: the key and everyone's links stay the same.
- autodo now knows when a passport, ID card or driving licence runs out and puts a card on Today four months before. Add one under a person in What I know, or file a scan of a passport or ID card: autodo reads the date on this computer, without an AI, and keeps the number hidden.
- Papers now shows the files from your Inbox folder that need a look: one I couldn't add, one waiting for the AI model, or one whose area I wasn't sure of. For that last one, answer "Yes" or move it to another area in one press, with Undo.
- Install autodo as an app on your computer: Chrome and Edge show an install icon in the address bar, and Safari on a Mac offers Add to Dock. autodo then opens in its own window with its own icon. Your browser needs to trust autodo's certificate first.
- The new autodo lan on command lets your phone and other devices at home reach autodo without installing it again, and autodo lan off makes it reachable from this computer only. The autodo status command shows which one is set.
- Screens now keep up by themselves: a new todo, mail that came in, a problem the checks find or a change made in another tab shows up without reloading the page.
- When autodo is not sure which area a mail belongs to, it asks you on Today and on the mail, with the areas as buttons in their colours. Another area moves the mail with its paper and todos, and Undo puts it back.
- Bookings in your mail become proper Calendar events: a hotel stay is one bar across its days ("Day 2 of 3" on Today), and a flight, train, ticket or parcel keeps its booking reference, seats and check-in link at hand, each with Copy. None of it goes into the calendar feed. A bill or receipt that is only in the mail's text is now filed on Papers too.
- You can move a mail or a paper to another area from where it is opened. A mail takes its papers and its open todo along, and autodo learns where mail like it belongs. Undo puts it all back.
- Proton Calendar and Google Calendar can subscribe to your calendar: turn on "Also for Proton or Google Calendar" under Calendar app link. You can show only "autodo" as the title there.
- You can steer which mail becomes a todo. On a todo from a mail, "Don't make todos like this" drops it and teaches autodo to skip mail like it, next to "Improve this" (the new name for "Change how this works"). An opened mail without a todo offers "Make a todo from this", and autodo writes the todo for you.
- Money now finds what comes back: subscriptions and other plans you pay every month, quarter or year. It says what they cost per month, asks when one goes up, adds a todo for a new one and before the last day to cancel a yearly plan, and lets you say "Not a subscription" or "It has stopped". Pick an account above In and out to see only its payments.
- When what autodo knows about an area grows too long to send to the AI whole, it writes a short summary each night and sends that instead, so nothing is quietly left out. What I know shows the summary on top of Facts, with what it's made from. Sorting incoming mail and papers into areas also shares its room by need, so a small area leaves more for a large one.
- autodo.now has docs now: plain steps for mail, AI, backups, the calendar feed and more. Where a setup step needs you, the app links straight to the right step.
- Energy, phone and internet contracts now sit on their plan in Money, with their fixed term, notice and what comes after, and "Change the contract" to correct them. A "Compare offers" todo comes 60 days before the fixed term ends, and once a year for energy that runs on. A phone contract gets a todo 30 days before the phone is paid off.
- Mail you sent that asks something now waits in a new Mail folder, Waiting, until an answer comes in. With no answer after 5 days, a todo to follow up comes on Today; "They answered" and "No answer needed" end the wait yourself. Settings has one row to pick the days or turn it off.
- A receipt or invoice for something that lasts, from € 50, now gives that thing a warranty in What I know: the day it was bought and until when it is covered, 2 years by law unless the paper says longer. The opened receipt says how long, Find answers "is it still under warranty?", and Change on the thing sets other dates. Manuals are a kind of paper too and join the thing they are about.

### Better
- After a restart, autodo knows sooner which computer makes the changes when you share your data through cloud storage: it no longer downloads the descriptions of saved copies it has read before.
- In Find or ask, the mails, papers and payments an answer used now open beside the chat, so the conversation stays in view. Clicking the find field opens Find at once, with your recent chats to pick up again (Show all lists every one) and things to try.
- Buttons that act are solid ink and buttons that open something have an ink edge, so a highlighted phrase never looks like a button. The highlighter is a marker stroke that no longer covers the line above, turns pink on butter paper, and is calmer at night.
- A todo now shows the mail it came from, and an opened mail shows all its todos, which you can do right there. Which kind of mail it is, you answer on the mail itself. You can also put a todo off for three days.
- An opened paper now starts with a short summary drawn as the paper itself. Tap the amount, date or sender to correct it, and do its todos right there. A payment that needs your answer asks its question on the payment.
- You choose where your papers and the backup live in Proton Drive or Google Drive: "Change the folder" on their rows takes a path from the top of the drive, folders in folders too, and moves everything there. Papers now start in "autodo papers" at the top. Setting up another computer finds a backup moved on Proton Drive by its folder.
- Your picture now shows next to your name in the sidebar and on the menu button on a phone, and the menu there opens Your profile.
- Settings is now simply every setting in one table. Your look moved to Your profile, what AI may cost to Connections, and the language to a new Regional settings section, where you can also choose a 12-hour clock.

### Fixed
- The find field no longer jumps when you click it. It stays where it is while the page you were on slides away and Find comes in.
- The calendar for Proton or Google Calendar now opens over HTTPS: Tailscale may fetch the link's certificate from Let's Encrypt, which autodo blocked before.
- Your theme and text size stay as you set them after you reload the page.
- When autodo itself fails while you log in, the login screen now says so, instead of telling you your name, password or passkey was wrong.
- The Back office opens again when there is no area yet, and says so instead of failing.
- Today no longer warns that a backup stopped working when the old backup job, which autodo replaced with copies to your cloud storage, once failed. Only the work autodo still does can show up as a problem.
- A paper that is a web page, a drawing or a script, for example one that came with a mail, is now only downloaded instead of opened inside autodo, so it can never run anything in the app.
- Papers no longer all land in Unsorted when an area has no folders yet: filing starts a fitting folder at the top.
- While the public calendar feed is on, other devices on your tailnet can no longer open autodo through the feed's Tailscale; only the feed itself is published.
- Today shows right after you log in. It used to wait for the health checks first, which took up to half a minute with cloud storage connected; the checks now start as you log in, and any problem they find shows up on Today moments later.

### Heads-up
- autodo's own certificate now only vouches for local names, so a copied key can't stand in for another website. Trust the certificate again on each device once. A host name that isn't local makes a new certificate.

## 1.0.0-rc.8 (2026-12-14)

### New
- Cloud storage now has its own place in Connections: connect Proton Drive and Google Drive side by side, disconnect one, and choose which one the backup goes to. Signing in no longer leaves the page waiting while the connection is set up.
- Pick one AI model for all my work, on this computer or online, in Connections. Connect OpenRouter by signing in, Anthropic or OpenAI with a guided key, or LM Studio and Ollama found here. Names are now hidden on this computer before anything goes online, without a local AI.
- A mailbox's "Change" in Connections opens its details: change the sign-in, trust a self-signed certificate such as Proton Bridge's, turn on "Tidy this mailbox" and set how it tidies, and bring in older mail after counting it. The web mail link follows the mailbox's preset and is no longer a setting.
- The Back office has an Areas section: add an area, rename it, say what it is about (earlier versions are kept), pick its paper from colour swatches, make it the default, and remove an area that holds nothing. An area's paper is no longer in Settings.
- An opened paper can now be moved to another folder, a subfolder or a new folder, and removed, each with Undo. Bills, receipts and statements say until when they are kept instead. Folders are made by filing, and one left empty goes away by itself.
- Choose where your papers are kept as ordinary files: in any connected cloud storage, in a folder on your computer, or only in autodo, and rename the cloud folder. The Inbox folder now lives with your papers, not inside the locked backup.
- Log in with a passkey: your fingerprint, your face or the screen lock is enough, with no name and no password to type. autodo offers to add one when you set it up and after a password login, and your password stays as the backup. The Back office has a new section, Your profile, for your name, your picture, your password and your passkeys; "This computer" is now called "This installation".
- Connections says who makes the changes once another computer uses the same data. From there you can ask to take over, hand over, take over from a computer that went quiet, and choose one of two versions. A cloud service's sheet can also put other autodo data from that account on this computer.

### Better
- Todo cards on Today open first, with "It's done" next to them, and an opened todo always shows how to do it, read from the mail and what autodo knows. "Change how this works" on a todo from a mail offers its choices right on the card, each with Undo. An opened mail's "Go to todo" opens that card on Today.
- In Connections you can now change a mailbox or AI model, keep a copy in the cloud when your data is only on this computer, and try again when the last copy failed. An empty Bank group says how statements come in.
- Night shift, text size, motion and language change the page as soon as you pick them, and "Text is large" and "Things move when they change: off" now take effect. Cards fold away with their stamp when you finish them, and buttons, links and rows show when you can press them.
- An opened mail is now easy to read: links show their own words instead of long addresses, "In short" only shows when autodo wrote a summary, and a mail from Proton Mail or Gmail has a link that opens it there. On a wide screen, mail and papers open in a wider sheet.
- In What I know you can change a fact or rule, put two people or things together with Undo, move them to another area, or say "Not the same". Rules also list the examples autodo learned from what you did. The per-area sliders, pins and marking facts sensitive by hand are gone.

### Fixed
- The changes on This computer and the questions about what I could do on Today are now in your language.
- A problem on Today now says what stopped and what to do next, in your language. Check again shows that it is checking, and This computer opens at once while its checks run.
- An opened paper shows the paper itself again, and amounts and dates in English read the usual way, such as "€2,420.00" and "December 8, 2026".
- Adding a passkey, or logging in with one, no longer fails with "refused" when autodo is opened through a proxy, such as the frontend's dev server, at a different port or over plain HTTP on localhost.
- A Dutch autodo now speaks Dutch in the places it still spoke English: the checks on This computer, two kinds of question on Today, the VAT period and renewal dates in the outlook, a paper's kind, where a mail was put, and the notes in Settings as text.

## 1.0.0-rc.7 (2026-12-10)

### Heads-up
- Areas are now a simple list instead of a tree. A new autodo starts with one area, Household, which you can rename, and anything you make without picking an area goes there. Each area keeps its own settings.
- autodo has a new look: Today, Mail, Papers, Money and Find or ask, with the Back office and Settings in your menu. Some screens of the old look are not back yet, such as the VAT return, reconciliation and net worth; what they did is kept.

## 1.0.0-rc.6 (2026-12-09)

### New
- The new autodo token command prints the setup token again, so you don't have to look for it in the log. The setup pages now point to it.
- Each area has a new How it sorts page: set how sure the assistant must be before it marks mail as action or noise, correct recent items, and preview the effect before saving. Your corrections now count on the very next mail. By default fewer mails are marked action or noise, and Eager keeps the old behaviour.

### Better
- Mail now makes todos only for clear requests by default, at most two per mail, and you can change that per area under How it sorts. When you dismiss a todo you can say why, and dismissing one as not something to do teaches the assistant straight away.
- Home and System status now show each problem once. A failing sync is one warning with one fix instead of five or six copies, checks that fail for the same reason point to it, and long error messages are shortened with the full text a click away.
- Areas are called areas everywhere now, and their pages moved to /areas, so update any bookmark to an area. Home asks you to review an action that can't be undone on its own page before you approve it. The Assistant page links to your conversations.

### Fixed
- Filed documents in currencies without cents, such as yen, or with three decimals, such as the Kuwaiti dinar, now get the right amount. An amount with more decimals than its currency allows, or an unknown currency, is no longer stored: the document is marked for review instead.
- On Windows, the PowerShell window you install autodo from now stays open when the installer finishes or fails, so you can read its output, such as the setup token or what went wrong.
- On Windows, the autodo command now works in PowerShell with the default execution policy, which used to refuse it. Running the installer again when autodo is already installed now updates the launcher and finishes without an error, so it also repairs an earlier install.
- The setup pages now tell you to use the autodo logs command to find the setup token, instead of a Docker command that only fits some installations.
- VAT amounts read from an invoice in a currency without cents, or with three decimals, now match the invoice's total instead of being off by a factor of 100 or 10.

## 1.0.0-rc.5 (2026-12-09)

### New
- You can now use your data from cloud storage on another computer, or restore a lost one with your recovery key, right in setup. Computers that share the data take turns: one makes changes while the others show it read-only, and you can hand over, take over or pick between two versions on the Cloud storage page.
- autodo now speaks Dutch. Choose Nederlands or English when you set it up, or later under Settings › Name and home network: every page, date and amount follows it, and the assistant writes its replies, todos and suggestions in that language.
- A file inbox for letters, scans, contracts, receipts and bank statements that don't come by mail. Upload them on the new File inbox page, or with Proton Drive drop them in the inbox folder. autodo picks the right area, files documents and imports statements, and then moves the files to an archive folder.
- Search across everything: find documents (including the text in their files), todos, deadlines, facts and people and things from the quick jump, filter by kind, area or person or thing, and the assistant can now find what you filed before. Add an embedding model to search by meaning too; it stays on this computer unless you choose otherwise.
- Search now also finds your mail (including its text and attachment names), what the assistant did and why, and your own earlier conversations. The assistant can find them in chat too.

### Better
- In Dutch, you can type amounts and prices with a decimal comma, such as 1.234,56, and fields that show an amount show it the Dutch way.
- When autodo sorts incoming mail and files into your areas, it now also looks at the people, places and things each area looks after. A letter that only names one of them, such as a property, lands in the area that holds it. Names are still replaced with placeholders before anything goes to a cloud model.

### Fixed
- Proton Drive sync works again: autodo now allows Proton's storage servers in Frankfurt and Zurich. If Proton Drive needs a storage server autodo doesn't allow yet, the error now names it instead of showing a long technical trace.

### Heads-up
- The monthly restore drill is gone, for now. autodo no longer downloads your cloud copy to test it, and Home and System status no longer warn about drills. Syncing to cloud storage and its warnings stay as they were.

## 1.0.0-rc.4 (2026-12-08)

### New
- In chat, you can now ask the assistant to find a person or thing by name, and to note or forget a fact about it. Removing a fact can be undone from the briefing. Replies use plain language, and hidden names no longer show up as codes such as CAR_1.
- Net worth can now show one total in a currency you choose, converted with the European Central Bank's daily reference rates. Switch exchange rates on under Connections; until you do, nothing is fetched and totals stay per currency. Each converted total names the rates and dates it used.
- A new Net worth page shows what you own and what you owe on any date, per area. It combines your bank balances with values you record for savings, investments, property, loans and pensions. Totals are per currency, and pensions are shown separately with their expected yearly payout.
- autodo can tell you on Home when a newer release is out. Setup asks first, and you can switch it off or follow release candidates under Name and home network. It only asks autodo.now which version is newest and sends nothing about you.

### Heads-up
- Backups now go to your own Proton Drive or Google Drive: connect it under Settings, Cloud storage, and autodo keeps an encrypted copy there, synced every 15 minutes. The backup folder, its old backups and the launcher's --backup option are gone.

## 1.0.0-rc.3 (2026-12-07)

### New
- On Windows, autodo now installs with one PowerShell command and runs in WSL's own containers, with no Docker Desktop and no administrator rights. Choosing Proton Bridge, Ollama or LM Studio now finds them on your computer by itself, so you no longer type a host name or follow a guide.
- A ledger for your bank accounts: import the statement files your bank lets you download (CAMT.053), or let the assistant import those that arrive by mail. Each account belongs to one area, importing a file twice never doubles anything, and every transaction shows the file it came from.
- The ledger also reads MT940 statement files, the text format most banks still offer next to CAMT.053, by upload or attached to mail. Use one format per account: the same payment in both formats is imported twice.
- Bank transactions are now matched to the invoices and receipts they pay. A clear match is linked on its own, and you can confirm or dismiss the rest on the new Match payments page under the ledger. Each invoice shows whether it's open, partly paid or paid, and you can filter documents on open ones.
- autodo now prepares your VAT (BTW) return for an area that enables the vat module, from its invoices, receipts and bank transactions, with an explanation of every box and a CSV for your administrator. It never files the return; you check it and file it yourself.

### Better
- If cosign is installed, the autodo launcher now checks that an image was signed by autodo's release workflow before it installs or upgrades, and stops if it wasn't. Without cosign, nothing changes.

### Fixed
- The notes of a test release now list only what is new since the one before, instead of repeating earlier items. A stable release still lists everything since the previous stable one.

## 1.0.0-rc.2 (2026-12-07)

### New
- Documents now live in folders per area: the assistant suggests a first set, files into them and can add a folder, and you can rearrange them. Scans and photos are read on your own computer, a new contract or policy replaces the one it renews, and invoices, receipts and statements are kept for seven years.
- Install autodo with one command on Linux or in WSL2, and keep it up to date with the autodo launcher. Before each upgrade your data is copied, and if the new version doesn't start, autodo goes back to the previous one on its own.
- autodo now has version numbers and signed releases. After an upgrade, a short What's new panel on Home tells you what changed, and the full list is one click away from the version in the sidebar.
- Todos can repeat and remind you as many days ahead as you like. Dates such as a contract's end date are now deadlines on their own page, and each one gets a todo when it comes up. You can follow your todos and deadlines in your calendar app with a private feed, or download them for import.
- autodo has a website at autodo.now, with the install command, what each release does and a changelog written for you.

## 1.0.0-rc.1 (2026-12-06)

### New
- Install autodo with one command on Linux or in WSL2, and keep it up to date with the autodo launcher. Before each upgrade your data is copied, and if the new version doesn't start, autodo goes back to the previous one on its own.
- autodo now has version numbers and signed releases. After an upgrade, a short What's new panel on Home tells you what changed, and the full list is one click away from the version in the sidebar.
- autodo has a website at autodo.now, with the install command, what each release does and a changelog written for you.
