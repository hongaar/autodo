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

Jobs run only while the vault is unlocked, so log in after every restart. Start a sync by hand on the
**Cloud storage** page or the **System status** page. Home warns when no sync succeeded in 48 hours.

Only the newest copy is kept. Older points in time are your cloud provider's version history (Google Drive
keeps revisions for about 30 days; Proton Drive keeps file versions depending on your plan).

## 3. More than one computer

Several computers can use the same data when they sign in to the **same** cloud storage account: set up the
second one with **Use existing data from cloud storage** and your own user name and password
([restore.md](restore.md)). One computer at a time makes changes; it holds the *write lease*
(spec `platform/shared-data`, ADR 0007).

Sharing between two different accounts is not supported, also not through a folder shared from one account to
another. Google Drive's `drive.file` access can't see files another account adds, and the owner chose to keep
Proton Drive the same (spike #146, owner answers Q108 and Q109). If each person has their own account, sign
every computer in to one of them, or use a separate account just for the shared autodo data.

- The others are **read-only**. A banner on every page says who is making changes on which computer, and they
  follow that computer's newest copy within a few minutes.
- **Request handover** on the **Cloud storage** page asks the holder for the lease. The holder sees the request
  on every page and chooses **Hand over**; its changes are published first. An unanswered request lapses after
  an hour.
- **Release the write lease** does the same without being asked. Stopping autodo also releases it, and the same
  computer takes it back at its next start if nobody else took it.
- **Take over** appears when the holder has not been seen for ten minutes, for example a laptop that was shut.
  Use it only when that computer is gone or off: if it made changes since its last copy, you get two versions.
- **Two versions**: when two computers changed the data separately, every computer turns read-only and the page
  shows both, with their row counts. Pick the one to keep. The other is kept in the cloud folder as a copy,
  listed on the page, until you delete it there. Nothing is merged.
- **Replace this computer's data with a vault from cloud storage** switches a computer that has its own data to
  other autodo data in the same account. The old data's cloud folder is left as it is.

Mailboxes and local AI models are tied to the computer that added them. They are read only there, and only while
it holds the write lease; elsewhere they show as *not reachable here*.

## What is in the folder

`vault.json` (the vault header, with wrapped keys only), `objects/…` (encrypted files and mail), and
`instances/<id>/…` per computer (the encrypted database copy, its manifest, `instance.json`, its lease file and
any version set aside). Everything but `vault.json` is encrypted by the vault. Each computer writes only its own
`instances/<id>/` and objects; only the lease holder writes `vault.json`. `inbox/` is reserved and left alone.

## When something is wrong

- *sign in again*: the provider no longer accepts the stored sign-in. Disconnect and connect again; the folder
  and its contents stay.
- *Google Drive answered 5xx* or *could not be reached*: the next run tries again; check the provider's status.
- *the Proton Drive CLI failed*: see the message. A CLI that Proton no longer accepts needs a newer autodo.
