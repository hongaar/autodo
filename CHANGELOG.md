# Changelog

What changed in each autodo release, written for the people who use it. Newest first.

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
