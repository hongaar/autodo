# Changelog

What changed in each autodo release, written for the people who use it. Newest first.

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
