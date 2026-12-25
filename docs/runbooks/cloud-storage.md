# Runbook: the cloud storage folder, for maintainers

What autodo writes to a user's Proton Drive or Google Drive (spec `platform/storage-backends`,
`platform/shared-data`, ADR 0007, ADR 0017). Connecting it, the backup and sharing between computers are in the
docs for users: <https://autodo.now/docs/cloud-storage>.

## Access

- **Google Drive**: device flow, scope `drive.file`, so autodo sees only the files it created. Files another
  account adds are invisible to it, which is why two accounts can't share one autodo's data (spike #146).
- **Proton Drive**: the official Proton Drive CLI in the image signs in through a link; its session is kept in the
  vault. A CLI that Proton no longer accepts needs a newer autodo.

## The folder

`autodo-<vault id>` in My Drive, or `/autodo/<vault id>` in Proton Drive:

- `vault.json`: the vault header, with wrapped keys only. Only the lease holder writes it.
- `objects/…`: encrypted files and mail.
- `instances/<id>/…` per computer: the encrypted database copy, its manifest, `instance.json`, its lease file and
  any version set aside after a fork. Each computer writes only its own.
- `inbox/`: reserved, left alone.

Everything but `vault.json` is encrypted by the vault.

## The sync

`sync` runs every hour (the setting `backup.every_minutes`) while the vault is unlocked: it uploads new objects and, when anything changed, an
encrypted copy of the database and its manifest, then removes older copies. Only the newest copy is kept; older
points in time are the provider's version history. Nothing checks the cloud copy on a schedule (constitution P8).
