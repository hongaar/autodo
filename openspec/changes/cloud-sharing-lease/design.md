# Design: cloud-sharing-lease

## Context
After `storage-drivers-sync`, each instance publishes, in its cloud vault folder, the vault header, objects and
its own newest generation (ADR 0017). The lease is `PermanentLease` (STO-003). ADR 0007 describes the lease,
read-only view, handover, takeover and forks; this change builds them on the cloud drivers, plus restore and
joining.

## Ports and adapters
- No driver changes beyond one new call on the `CloudDriver` port: `vaults(credentials)` lists the vault folders
  the signed-in account can see (`autodo-<vault id>` on Google Drive, `/autodo/<vault id>` on Proton Drive),
  each with the vault id only. Both drivers already create and find these folders; listing is one more read on
  the same hosts.
- Lease rules (claim comparison, liveness, descent, fork detection) are pure functions in
  `core/lease.py`, next to `core/generations.py`. The service that runs them (`autodo/sharing.py`) sees only
  the `StorageBackend` and `CloudDriver` ports (P6).
- `ports/lease.py` grows from `PermanentLease` to a `Lease` with states `holder`, `claiming`, `reader`, `forked`.

## Decisions

### D1 One lease file per instance
`instances/<id>/lease.json.enc`, encrypted with the objects key like `instance.json`:
`{state: claiming|held|released, claimed_at, heartbeat, user, machine, handover_requested_at?}`.
ADR 0007 had `claim.json` and `handover.json`; one file means one put per heartbeat, and both are written only
by their own instance anyway (SHR-009). User and machine names live inside the ciphertext, so the banner works
without reading a database.

### D2 Descent by version vector, not by parent chain
Retention keeps only each instance's newest generation (Q41), so a parent chain breaks after one step. Each
manifest (version 3) gets `descends_from: {instance_id: seq}`: the newest generation of every instance this one
contains. A new generation copies the vector of the generation it imported and sets its own entry. Generation A
descends from B when `A.vector[i] >= B.vector[i]` for every `i`. Two newest generations where neither descends
from the other are a fork (SHR-008). Manifest version 2 (no vector) is read as `{own id: own seq}`, so existing
folders keep working. The `<seq>-<parent>` file name stays as it is.

### D3 Readers keep a full local copy
A reader imports the newest generation into `/state` like a restore: database copy and every object it lists
into the local store, verified (STO-010), then swapped in under the database lock. Objects are
content-addressed, so the import downloads only what's missing. This keeps reading fast and offline, and makes
the later takeover (SHR-007) cheap. The import runs as the reader's `sync` job (STO-008.d) and also from the
lease loop when it sees a newer manifest, which gives the five-minute bound of SHR-004.

### D4 Fixed timings
Heartbeat every minute, settle window 30 seconds, time to live 10 minutes (SHR-009). ADR 0007 asked for
configurable values tuned to sync-client lag. Both cloud drivers are consistent once a put returns, so there is
no lag to tune for, and fixed values leave nothing for P14 to put on a settings page. A heartbeat is one small
put per minute: about 1,440 a day, well inside Google Drive's quota. For Proton Drive that is one CLI run per
minute (see Q2).

### D5 The lease loop
A background thread, started on unlock when cloud storage is connected, does the claim, heartbeat, handover
polling and newer-generation polling. It records no job runs, since a run a minute would bury the job history;
state changes are audited instead (claim won or lost, release, handover, takeover, fork). When the cloud is
unreachable the holder keeps holding and keeps working (ADR 0007: offline work is safe, a fork is possible);
a reader stays a reader.

### D6 Writes refused in one place
Refusal on a reader is middleware: every non-safe HTTP method is refused with `423 Locked` and the holder's name,
except a short allowlist (login, logout, lease actions, fork resolution, replacing data, `sync` and the
computer's own cloud sign-in). A reader's scheduler offers only `sync`, which imports there, and every other job is refused. The
reader's local copy stays writable for its own logins and job runs; the next import replaces them.

### D7 Restore and join in the wizard
The wizard holds the cloud credentials and the downloaded header in memory until the user unlocks. The vault
and the credentials are written only after the generation is downloaded into a staging folder and verified;
then the staging folder is moved into place (SHR-001, CFG-001.b). The existing-data path has no updates
step: the release check is a setting in the shared database, already chosen for that vault. The joining instance gets a new instance id.
A recovery-key restore sets a new password, which changes the vault header, so it needs the lease: it is
allowed only when the holder's heartbeat is stale, and it takes over with the same confirmation as SHR-006
(SHR-001.f).

### D8 Fork resolution
The picking instance takes the lease, imports the picked branch, publishes a generation whose vector is the
maximum of both branches (so it descends from both and the fork ends everywhere), and copies the branch not
picked to `instances/<own id>/set-aside/<instance>-<seq>.{db,manifest}.enc`, since it may not write in the other
instance's folder (P15). Retention keeps set-aside copies and the objects they list until a user deletes them.

### D9 What a reader sees of its own settings
Settings stored in `/state` per instance (LAN access, host names, release check, cloud sign-in) stay editable on
a reader: they are not shared data. Everything in the database is read-only. The instance name is in the
database (USR-008), so renaming waits for the lease.

## Data leaving the machine
Through the connected driver only: the encrypted lease file per instance (D1), the existing generations and
objects, and, in setup, a listing of the account's autodo folders and downloads from the chosen one. No new host.

## Risks
- A holder that sleeps and wakes past the time to live after a takeover makes a fork. That's ADR 0007's accepted
  cost; SHR-008 handles it.
- A large archive makes joining slow. The wizard shows progress per object; it doesn't try to be lazy (D3).
- Sharing works only for instances signed in to the **same cloud account** (Q75 A, spike #146).

### D10 Replacing this computer's data (SHR-011)
The page reuses the wizard's unlock and staged download (D7) with the already connected credentials. The new
vault, database and local store are verified in a staging folder in `/state`, then swapped in under the
database lock; the old vault, database, local store, sealed credentials and lease loop are removed only after
the swap. Instance settings in `/state` (LAN access, host names) and the machine name stay; settings kept in the
database, such as the release check, are the new vault's.
The instance gets a new instance identifier in the new vault, as a joining one does, and the cloud credentials
are sealed again under the new vault's `cloud` key. "Changes in no cloud copy" means: no cloud storage, or the
database or objects differ from this instance's newest complete generation (the same comparison as STO-008.b).
After the swap every session ends, and users log in with the new vault's accounts.

## Owner answers (PR #145)
- **Q75 (Q1) A:** sharing only between instances signed in to the same cloud account; the UI says so. Spike
  #146 investigates sharing between accounts.
- **Q76 (Q2) A:** the same timings for both drivers (D4).
- **Q77 (Q3) B:** an instance with its own data can switch to another vault from the `Cloud storage` page
  (SHR-011, D10).
