# Runbook: backups

Backups are encrypted with restic, using a password derived from the app vault (spec `platform/backup-restore`,
ADR 0003, ADR 0006). There is no separate backup password to keep: the recovery sheet is enough to restore.

## 1. Choose a backup folder

Pick a folder that is **separate from `/state` and the storage folder**, and ideally copied off this machine by a
sync client (for example a folder inside the Proton Drive desktop client's folder). Mount it into the container,
for example `-v "<sync folder>/autodo-backup":/backup` (see [container.md](container.md)).

## 2. Set it on the settings page

On **Settings → Backups**, enter the folder (the mounted `/backup` is suggested) and save. autodo:
- creates the restic repository in `<folder>/restic`, or finds the one it made earlier
- refuses a folder that holds another instance's backups, a relative path, a folder inside `/state` or the storage
  folder, or one inside a git repository
- writes `<folder>/vault-header.json`, a copy of the vault header with only wrapped keys in it. With the recovery
  key, this copy opens the backups on a new machine. It is kept up to date whenever users or the recovery key
  change, and after every backup.

## 3. What runs, and when

| Job | Interval | What it does |
|---|---|---|
| `backup` | daily | an encrypted copy of the database, the storage folder (vault header and objects), the TLS files and `instance.json`, with a manifest; then retention: 7 daily, 5 weekly, 12 monthly, 8 yearly |
| `backup-check` | weekly | `restic check` with a 5% data sample |
| `drill` | monthly | `restic check --read-data`, restores the latest snapshot into a scratch folder and verifies it against its manifest |

Jobs run only while the vault is unlocked, so log in after every restart. Start any job by hand from the
**Health** page. The dashboard warns on every page when no backup succeeded in 48 hours, or no drill in 35 days.

## When something is wrong

- *no backup target is set*: set it on the settings page.
- *holds another instance's backups*: that folder belongs to another vault. Choose a new, empty folder.
- *restic check failed*: the repository is damaged. Make a new target folder, run a backup, and keep the old
  folder until you know what happened.
- Disk space: the health page measures `/state`, the storage folder and the backup folder.
