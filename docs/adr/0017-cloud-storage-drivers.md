# ADR 0017: Cloud storage drivers replace backups

- Status: accepted (owner approval 2026-12-07, change `storage-drivers-sync`, PR #127: Q37, Q38 to Q45)
- Date: 2026-12-07
- Supersedes: [ADR 0003](0003-backup-restic-proton.md)

## Context
Backups ran restic into a host folder mounted at `/backup`, which a sync client mirrored off the machine. That
needed a mount, a sync client on the host and a second copy of the data that drifted from the first. Step 7c
(#95) wants one path off the machine that also serves sharing between instances later (ADR 0007).

## Decision
- **The container volume is the store.** The local store is always `/state/storage`. The launcher mounts no
  host folder; the app ignores a leftover `/backup` or `/shared`.
- **One optional cloud storage driver per instance**, chosen in setup or on the `Cloud storage` page:
  - `proton_drive`: the official Proton Drive CLI, pinned and checksum-verified in the image. The CLI keeps its
    session in `PROTON_DRIVE_CACHE_DIR` with `PROTON_DRIVE_CREDENTIALS_STORE=unsafe_file`; autodo writes it into a
    fresh folder on `/dev/shm` for each call and seals it back into the vault after. Its traffic goes through an
    in-app CONNECT proxy that tunnels only to Proton's declared hosts. The SDK was not used: it has no login or
    session handling (spike #9).
  - `google_drive`: Drive API v3 through Google's official Python client, scope `drive.file` only, signed in
    with the OAuth device flow. The client is the project's own ("TVs and limited input devices"); a user may
    enter their own. Requests go through a transport that refuses any host but `oauth2.googleapis.com` and
    `www.googleapis.com`.
  - Without a driver, setup asks for an explicit acknowledgement, and Home and the health page warn.
- **What is synced** (one folder per vault): the vault header, the encrypted objects, and per instance an
  encrypted `instance.json` and database generations (an online-backup copy plus a manifest). Only the vault
  header is not encrypted by the vault; it holds wrapped keys only. `inbox/` is reserved for step 9.
- **The `sync` job** runs every 15 minutes while cloud storage is connected: upload missing objects, then, if
  the data changed, the database copy and last the manifest. A generation counts only once its manifest is
  stored.
- **History:** only the newest complete generation is kept (owner answer Q41). Older points in time are left
  to the provider's version history. An object is removed from the cloud only when the newest generation does
  not list it and the local store no longer holds it.
- **Drill:** monthly, the `drill` job downloads the newest generation and its objects from the cloud and
  verifies them against the manifest. *Removed 2026-12-08 (change `remove-restore-drill`, #153); bringing a
  drill back is #154.*
- **Restore** from cloud storage comes with the next change, `cloud-sharing-lease`, together with joining
  (owner answer Q40).
- **Credentials** are sealed with the vault's `cloud` purpose key in `/state/cloud/credentials.enc`; the chosen
  driver and account name are in `instance.json` (not secret).

## Consequences
- No host mount and no sync client are needed; the install is one volume.
- The pinned Proton CLI must be updated before Proton turns off older clients (a cryptography change is
  planned for late 2026 or early 2027). A failing call shows as a failed `sync` and the 48-hour warning.
- Proton's block-storage hosts are handed out by its API, per region. The driver lists the ones observed,
  `fra-storage.proton.me` and `zrh-storage.proton.me`, by name (change `proton-block-hosts`, owner answer Q90:
  an exact list, not a pattern). Another region stays refused; the failed call names the host, and adding it
  is a reviewed change.
- Between this change and `cloud-sharing-lease`, a lost instance cannot be restored through the UI, although
  its data is safe in the cloud.
- The cloud provider sees file counts, sizes and times, and a folder name containing the vault identifier.

## Amendment (2026-12-08, change `cloud-sharing-lease`)
- **Restore** is in the setup wizard: *Use existing data from cloud storage* signs in, lists the account's vault
  folders (a new read-only driver call, on the same hosts), unlocks with a password or the recovery key, and
  keeps the newest generation only after verifying it. The same flow joins a second computer, and the
  `Cloud storage` page can replace a computer's data with another vault of the account (owner answer Q77).
- **The lease** of ADR 0007 decides which instance runs `sync` as a publisher; on a reader, `sync` imports the
  newest generation instead. Retention keeps objects that other instances' newest generations or set-aside
  copies list.

## Amendment (2026-12-25, change `hourly-backups`)
- **`sync` runs every hour** by default, and how often is a setting, `backup.every_minutes` (15 to 1440).
- **Times of the last look** at a mailbox, a bank or the calendar feed don't count as a change, so they publish no
  generation.
