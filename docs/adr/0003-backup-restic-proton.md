# ADR 0003: Backups with restic to Proton Drive

- Status: superseded by [ADR 0017](0017-cloud-storage-drivers.md) (2026-12-07, change `storage-drivers-sync`).
  Previously accepted; the transport choice was confirmed by a Phase 1 spike.
- Date: 2026-11-30

## Decision
- **Engine:** restic (encrypted, deduplicated snapshots). Before each run, use the SQLite online-backup API to
  take a consistent DB snapshot. Back up the data dir (DB snapshot, raw, documents, mail, invoices, config) plus
  the `pass` store, together with a manifest of table row counts and raw-file sha256s.
- **Offsite transport:**
  - Primary: the restic repo lives in a folder that the **official Proton Drive Windows client** syncs, set to
    "always keep on device". It mirrors deletes, so `prune` stays consistent.
  - Restores and drills: the **official Proton Drive CLI** (0.9.0, Oct 2026,
    [download](https://proton.me/download/drive/cli/index.html)) downloads the repo onto a clean machine.
  - Rejected: rclone `protondrive` (beta, reliability complaints).
- **Schedule:** a daily systemd user timer with `Persistent=true`. It runs when WSL2 is active, with no
  keep-alive. The dashboard warns when the last successful backup is more than 48 h old.
- **Retention:** `--keep-daily 7 --keep-weekly 5 --keep-monthly 12 --keep-yearly 8`, which covers the 7-year
  fiscal retention. Weekly `prune` and `check --read-data-subset=5%`, monthly `check --read-data`.
- **Drills:**
  - Automated, monthly: download from Proton Drive, restore the latest snapshot, run `PRAGMA integrity_check`,
    compare against the manifest, and record the result.
  - Manual, quarterly: follow [the restore article](https://autodo.now/docs/restore/) on a throwaway WSL distro.
- **Key chain:** the restic password (diceware) and an export of the GPG private key that protects `pass` live
  in (1) Proton Pass and (2) a printed recovery sheet, kept somewhere safe, with a copy for a trusted second person. The
  sheet also holds the storage provider's account recovery codes.

## Consequences
- Offsite sync depends on the Windows Proton Drive client running. The drill catches it if it stops.
- Double encryption: restic on top of Proton's E2EE. This is acceptable.

## Amendment (2026-11-30, change `phase-1c-backup-restore`)
- **Automated drill source.** The monthly automated drill restores from the configured repository path, which is
  the local folder the Proton Drive client syncs. It does not download from Proton Drive.
  - The official Proton Drive CLI signs in through a browser and keeps its session in the OS keyring, or in a
    plaintext session file on headless Linux. An unattended download would need a long-lived Proton session
    token at rest in WSL.
  - The off-machine copy is proven by the **quarterly manual drill** ([the restore article](https://autodo.now/docs/restore/)),
    which downloads the repository with the CLI on a throwaway distro.
  - Automating the download is still open.
- **Password handling.** restic reads the password through `--password-command "pass show
  autodo/backup/restic-password"`. It's never passed as an argument or an environment variable. Non-interactive
  `pass` calls use `--pinentry-mode=error`, so a job can never pop up a passphrase prompt.

## Amendment (2026-11-30, change `constitution-self-contained`)
- **Where it runs.** restic runs inside the container (ADR 0005), and only on the instance that holds the write
  lease (ADR 0007). The repository is a bind-mounted folder (`/backup`) that the Proton Drive client syncs, as
  before.
- **What it backs up.**
  - A consistent snapshot of the encrypted working database.
  - The encrypted objects and the vault header.
  - The manifest.

  There's no `pass` store to include any more.
- **Password.** The restic password is derived from the vault data key (ADR 0006) and handed to restic on stdin.
  For the existing repository, the derived password is added with `restic key add` before the old key is
  removed.
- **Key chain.**
  - The recovery sheet holds the vault **recovery key** and the Proton account recovery codes.
  - The recovery key unlocks the vault, and the vault yields the restic password.
  - The GPG key export is no longer needed once the `pass` import is done.
  - Until the `vault` change lands, the current key chain stays in force.
- **Restore.** "Install the image → restore from the UI (point at the repository, enter the recovery key) →
  run". The quarterly manual drill follows this route on a clean machine.

## Amendment (2026-12-02, change `constitution-assistant-platform`)
- **Target chosen by the user** (constitution P8 v1.0). The restic repository can be any restic-native backend
  (local path, SFTP, S3-compatible, Backblaze B2, REST server) or a folder inside a sync folder (Proton Drive,
  Dropbox, OneDrive). Proton Drive is no longer the only target.
- **The storage backend is not a backup.** The backup target must be separate from the storage backend that
  holds the live shared data (ADR 0007). Backups still run only on the lease holder, and the password is still
  derived from the vault.
- **Export and import.** The UI also offers a single encrypted export file, and an import from one, for moving
  between storage backends. These are separate from restic snapshots.
- **Drill download.** Each target type defines its own download step for the drill. Proton Drive keeps the
  manual quarterly route described above.
