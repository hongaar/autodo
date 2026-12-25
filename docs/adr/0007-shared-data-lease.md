# ADR 0007: Shared data location with a single-writer lease

- Status: accepted (owner approval 2026-11-30, change `constitution-self-contained`)
- Date: 2026-11-30

## Context
Two people in a household each run their own instance on their own laptop. They want both instances to use the
same data, through a folder that a sync client (for example Proton Drive) syncs between the two machines. Sync clients:
- ignore SQLite locks
- copy `-wal` files separately from the database
- make "conflict copies" when two machines change one file
- deliver changes after a lag of unknown length

A live database in the sync folder would get corrupted. The owner chose a lease with a read-only view over
concurrent editing.

## Options
1. Live SQLite database in the sync folder.
2. Each instance appends to its own encrypted change log, and every instance rebuilds its database from all
   logs. Both can edit at once, but every write needs merge rules.
3. **A single writer holds a lease and publishes snapshot generations. The other instance reads the latest one
   read-only.**

## Decision
Option 3.
- **The live database is never in the sync folder.** Every instance works on its own copy in `/state` (ADR 0005).
- **Each file has one writer.** An instance writes only under `instances/<instance-id>/`, so the sync client
  never makes conflict copies:

  ```
  vault.json                           key slots (ADR 0006); written only by the lease holder, when users or keys change
  objects/<hmac>                       encrypted raw files, documents, mail; content-addressed, never rewritten
  instances/<id>/instance.json         user, machine name, app version, last seen
  instances/<id>/claim.json            lease state: none | claiming | held | released, with claimed_at and heartbeat
  instances/<id>/handover.json         a request for the current holder to release
  instances/<id>/generations/<seq>-<parent>.db.enc   database snapshots published while holding the lease
  ```

  Writes go to a temporary file and are then renamed, so a reader never sees half a file.
- **Taking the lease:**
  1. The instance writes `claiming`.
  2. It waits a settle window (configurable, defaulting to longer than the measured sync lag).
  3. It re-reads every other instance's claim. If another live claim exists (heartbeat within the TTL), the
     earlier `claimed_at` wins, with the lower instance ID as tie-break. The loser withdraws.
  4. Otherwise it writes `held` and keeps a heartbeat.
- **Before writing,** the holder imports the newest generation from any instance whose chain extends its own.
- **Publishing:**
  - The holder publishes a generation (a SQLCipher snapshot made with the online backup API) on an interval,
    when idle, and on release.
  - Each generation names its parent generation.
  - Old generations are pruned after N generations, except fork branches. History lives in restic, not in the
    sync folder.
- **Readers:** an instance without the lease opens the newest generation read-only. Every write action is turned
  off, and a banner says "Locked by `<user>` on `<machine>` since …, last seen …". A "Request handover" button
  writes `handover.json`, and the holder's UI offers to publish and release.
- **Stale lease:** when the holder's heartbeat is older than the TTL (for example a laptop shut without
  releasing), another instance may take over after explicit confirmation in the UI.
- **Forks:**
  - Two generations with the same parent mean a fork. This happens when the sync lag beats the settle window,
    or when a stale holder worked offline.
  - Every instance that sees a fork turns read-only.
  - The UI shows both branches (who, when, what changed in counts), and a user picks one. The other branch is
    kept as a file, and nothing is merged automatically (P15).
  - Ingestion is idempotent (P4), so re-dropping the losing branch's input files recovers its imports.
- **Jobs and backups** run only on the lease holder.
- **Joining:**
  - A second instance pointed at a location that already holds a vault offers "Join". The user logs in with
    their own account, which unwraps their slot.
  - The location wizard refuses anything that isn't writable or lies inside a git worktree (P2). It also
    refuses a folder that holds unrelated files.
  - It explains how to add the mount for the detected runtime.

## Consequences
- Only one person can change data at a time. The other can still read everything, which matches how a household
  admin tool is used.
- Offline work by the holder is safe but can cause a fork that a person must resolve.
- The settle window and TTL depend on the sync client's real sync lag. Until it is measured, the
  defaults are a 1-minute heartbeat, a 3-minute settle window and a 15-minute TTL, all configurable. The
  `shared-data` change measures the lag before it ships.
- A single instance without `/shared` works as before: it is the permanent holder of its own lease.

## Amendment (2026-12-02, change `constitution-assistant-platform`)
- **Any storage backend.**
  - The shared location is any `StorageBackend`: `local_dir`, `sync_folder`, or a native driver such as Google
    Drive, S3, WebDAV, or Proton Drive if the spike in issue #9 allows it.
  - The protocol needs only atomic whole-object put, get, list by prefix and delete. "Each file has one writer"
    keeps it free of conditional writes and of the sync client's conflict copies.
  - For native drivers, "write to a temporary file, then rename" becomes an atomic whole-object put.
- **Single instance.**
  - `local_dir` is tied to its machine, and it is the single-instance mode. The instance is the permanent lease
    holder.
  - Steps 1–7 of the roadmap run in this mode. The lease, read-only view, handover and fork handling arrive in
    step 8 (`sharing-and-backup`).
- **Tied connections under the lease.** Jobs that need a connection tied to one instance run only there, and only
  while that instance holds the lease. Other instances show the connection as "not reachable here".
- **Settle window and TTL** are tuned per backend. Sync folders need sync lag headroom, while native drivers are
  consistent at write time.


## Amendment (2026-12-07, change `storage-drivers-sync`)
- **Drivers:** the shared location is a cloud storage driver, `proton_drive` or `google_drive` (ADR 0017).
  `sync_folder` and `/shared` are no longer planned; `local_dir` is the instance's own store in its volume.
- **Layout:** the vault header is `vault.json`; `instances/<id>/instance.json` is encrypted by the vault like
  everything else but the header. `inbox/` is reserved for step 9.
- **History:** only the newest complete generation of each instance is kept (owner answer Q41); there is no
  restic history any more.
- **Restore and joining** arrive together in the next change, `cloud-sharing-lease`.

## Amendment (2026-12-08, change `cloud-sharing-lease`)
Built on the cloud drivers (owner approval Q74 to Q78, PR #145). Where this differs from the decision above:
- **One lease file per instance:** `instances/<id>/lease.json.enc`, encrypted by the vault like
  `instance.json`, holds the state (`claiming`, `held`, `reading`), the claim time, the heartbeat, the user and
  machine for the banner, and a pending handover request. It replaces `claim.json` and `handover.json`.
- **Fixed timings:** a 1-minute heartbeat, a 30-second settle window and a 10-minute time to live, for both
  drivers (owner answer Q76). Native drivers are consistent once a put returns, so there is no sync lag to tune.
- **Descent by version vector:** only each instance's newest generation is kept, so a parent chain breaks. Each
  manifest names, per instance, the newest generation it contains; one generation descends from another when
  its vector is at least as high everywhere. Newest generations of which none descends from all others are a
  fork. A fork resolution publishes a generation whose vector is the maximum of all branches.
- **Set-aside copies:** the branch not picked is copied into the resolving instance's own folder
  (`instances/<id>/set-aside/`), since it may not write in another instance's folder, and kept with the
  objects it lists until a user deletes it.
- **First holder:** an instance alone in its folder (it just connected, or it held the lease before leases
  existed) holds at once; a holder that stopped holds again at its next start when nobody claimed since.
- **Readers keep a full copy**, imported and verified like a restore, so reading works offline and a takeover
  is cheap. Instances that join are registered in the data by the holder.
- **Same account only:** instances share a folder only when they sign in to the same cloud account (owner answer
  Q75). Spike #146 found sharing between accounts not viable with Google Drive's `drive.file`, and the owner
  kept both drivers to one account (Q108 A, Q109 A).

## Amendment (2026-12-25, change `hourly-backups`)
- **A holder alone** (no other instance with a live heartbeat) looks at the folder and beats every five minutes
  instead of every minute, half of the time to live. Each look costs a cloud call, on Proton Drive a run of its CLI.
