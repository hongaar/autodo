# Runbook: cloud storage

autodo keeps its data in its container volume. Cloud storage keeps an encrypted copy in your own Proton Drive or
Google Drive, and is the only backup (spec `platform/storage-backends`, ADR 0017). Without it, losing this
computer or its autodo volume loses the data.

## 1. Connect it

In the setup wizard, right after the recovery sheet, or later on **Settings → Safety → Cloud storage**:
- **Google Drive**: the page shows a code and `https://www.google.com/device`. Enter the code there, on any
  device, and approve. autodo asks only for access to the files it creates itself (`drive.file`).
- **Proton Drive**: the page shows a Proton sign-in link. Open it on any device and sign in. autodo never sees
  your password; the official Proton Drive CLI in the image keeps its session, which autodo stores in the vault.

autodo then makes its own folder: `autodo-<vault id>` in My Drive, or `/autodo/<vault id>` in Proton Drive. One
cloud storage at a time: to switch, disconnect first. Disconnecting deletes nothing in the folder.

## 2. What runs, and when

| Job | Interval | What it does |
|---|---|---|
| `sync` | every 15 minutes | uploads new objects, then, if anything changed, an encrypted copy of the database and its manifest; then removes older copies |
| `drill` | monthly | downloads the newest copy and its objects from the cloud and checks them against the manifest |

Jobs run only while the vault is unlocked, so log in after every restart. Start either one by hand on the
**Cloud storage** page or the **System status** page. Home warns when no sync succeeded in 48 hours, when the
latest drill failed, or when no drill succeeded in 35 days.

Only the newest copy is kept. Older points in time are your cloud provider's version history (Google Drive
keeps revisions for about 30 days; Proton Drive keeps file versions depending on your plan).

## What is in the folder

`vault.json` (the vault header, with wrapped keys only), `objects/…` (encrypted files and mail), and
`instances/<id>/…` (the encrypted database copy, its manifest and `instance.json`). Everything but `vault.json`
is encrypted by the vault. `inbox/` is reserved and left alone.

## When something is wrong

- *sign in again*: the provider no longer accepts the stored sign-in. Disconnect and connect again; the folder
  and its contents stay.
- *Google Drive answered 5xx* or *could not be reached*: the next run tries again; check the provider's status.
- *the Proton Drive CLI failed*: see the message. A CLI that Proton no longer accepts needs a newer autodo.
- A failed drill names the object or table that doesn't match. Run a sync, then the drill again; if it fails
  again, keep this computer running and report it.
