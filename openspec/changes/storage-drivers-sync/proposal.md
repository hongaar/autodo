## Why

autodo keeps everything in the container's state volume, and gets it off the machine with restic snapshots
to a folder that a sync client mirrors. That needs a host folder mounted at `/backup`, a sync client on the
host, and a second copy of the data that drifts from the first. Step 7c (#95) replaces this with one path:
a **cloud storage driver** keeps the volume's data in sync with the user's own cloud storage, and that copy is
the only backup and restore path. It also lays the ground for sharing one store between instances (the next
change, `cloud-sharing-lease`).

## What Changes

- **The container volume is the store.** The local store is always `/state/storage` inside the state volume.
  The launcher no longer takes `--backup` and mounts no host folder; the app no longer checks `/backup` or
  `/shared`.
- **Cloud storage is optional but strongly recommended.** Setup gets a `Cloud storage` step after the
  recovery sheet: connect Proton Drive or Google Drive, or skip after ticking that losing this computer or its
  autodo volume then loses the data. While none is connected, Home and the health page warn prominently.
- **Two drivers**, both passing the existing storage contract suite:
  - `proton_drive`, through the **official Proton Drive CLI**, pinned and checksum-verified in the image.
    Its session lives in the vault, never in plain text on disk; its traffic goes through an in-app proxy
    that allows only Proton's declared hosts.
  - `google_drive`, through the **official Google API client** (Drive API v3), scope `drive.file` only,
    signed in with Google's device flow (a code to enter at google.com/device), tokens in the vault.
- **What is synced:** the vault header, the encrypted objects (documents, raw files, mail), and this
  instance's encrypted database generations with their manifests, under one folder per vault, in the layout
  of ADR 0007. An `inbox/` prefix is reserved for step 9 (#93) and left alone.
- **Sync job:** a `sync` job every 15 minutes uploads new objects, then publishes a new generation when the
  database changed. Only the newest complete generation is kept; older points in time are left to the cloud
  provider's own version history (owner answer Q41 B).
- **No restore yet:** restore from a backup folder goes away. Restoring from (or joining) data in cloud
  storage arrives with the next change, `cloud-sharing-lease` (owner answer Q40 B). Until it lands, a lost
  instance cannot be restored, although its data is safe in the cloud.
- **Drill:** the monthly `drill` downloads the newest generation and its objects from cloud storage into a
  temporary folder and verifies them against the manifest.
- **BREAKING, no migration:** the `backup` and `backup-check` jobs, restic, the backup target, the `/backup`
  mount, the vault header copy next to backups, and the `--backup` launcher option are removed. Existing
  restic repositories are left untouched on disk. No export or import path exists or is added.
- **Constitution v1.6** (needs explicit owner approval): P8 is rewritten around cloud storage (no separate
  backup target, no export/import); P1, P13 and P14 follow. ADR 0017 supersedes ADR 0003; ADRs 0004, 0005
  and 0007 are amended.

## Capabilities

### New Capabilities
- none

### Modified Capabilities
- `platform/storage-backends`: local store fixed to the volume (STO-002, STO-004); cloud storage, drivers,
  sync, generations, retention, drill, warnings, egress, credentials (ADDED STO-005 to STO-015)
- `platform/backup-restore`: every requirement removed (BAK-001 to BAK-009); the capability is retired
- `platform/settings-ui`: setup steps and settings home (CFG-001, 005); the backup page CFG-004 is replaced by the `Cloud storage` page CFG-006; the setup-or-restore choice CFG-002 is removed
- `platform/container-runtime`: image carries the Proton Drive CLI instead of restic, `/state` is the only
  checked mount, jobs `sync` and `drill` (CTR-001 replaced by CTR-009, CTR-003, CTR-006)
- `platform/launcher`: no `--backup`, no host path (LCH-002, 003, 006, 008, 010, 018)
- `platform/vault`: secrets for helper programs, the cloud copy of the header, purpose keys (VLT-004, 005, 006, 007)
- `platform/system-health`: `cloud-storage` check replaces `backups`; disk space and storage checks (HLT-004, 006, 008)
- `platform/scheduler-jobs`: job list and examples (JOB-001, 002, 004, 005)
- `platform/users-and-audit`: job example (USR-006)
- `platform/web-ui`: the settings page name and Getting started step (UIX-002, UIX-014)
- `platform/releases`: the upgrade test no longer makes a backup (REL-006)

## Scenario IDs

| | IDs |
|---|---|
| **Added** | STO-005.a–c; STO-006.a–d; STO-007.a–c; STO-008.a–c; STO-009.a; STO-010.a–b; STO-011.a–c; STO-012.a–b; STO-013.a–c; STO-014.a–b; STO-015.a–b; CFG-006.a–c; CTR-009.a–c (CTR-001's rules, Proton CLI instead of restic) |
| **Modified** | STO-002.a–b; STO-004.b; CFG-001.a; CFG-005.a; CTR-003.c–d; CTR-006.a–e; LCH-002.a; LCH-003.a–b; LCH-006.a; LCH-008.b; LCH-010.a; LCH-018.a; VLT-004.a; VLT-005.c; VLT-006.c; VLT-007.a; HLT-004.a–d; HLT-006.a–c; HLT-008.a–b; JOB-001.a–b; JOB-002.a; JOB-004.a–b; JOB-005.a; USR-006.b; UIX-002.b; UIX-014.a–b; REL-006.a |
| **Removed** | BAK-001.a–d; BAK-002.a–b; BAK-003.a–b; BAK-004.a; BAK-005.a–b; BAK-006.a–b; BAK-007.a–c; BAK-008.a; BAK-009.a–c; CFG-002.a; CFG-004.a–b; CTR-001.a–c |

## Constitution check

- **P1 (amended):** new outbound hosts, all declared by the drivers and enforced: Google
  (`oauth2.googleapis.com`, `www.googleapis.com`) and Proton (the API and block-storage hosts of the pinned
  CLI, listed exactly in the driver; see design D4). Everything stored in the cloud is encrypted by the vault,
  except the vault header, which holds only wrapped keys (VLT-001). No LLM egress.
- **P2:** test doubles only: a fake Drive API server and a fake Proton CLI. No real account in tests or CI.
- **P3:** writes to the autodo folder in the user's cloud storage are autodo's own storage, like the local
  store, not an effect on the user's world. The drivers can reach only that folder (`drive.file` on Google; a
  path guard on Proton). No money is moved.
- **P4:** generations and objects are immutable once published; objects are content-addressed.
- **P6:** the drivers are adapters behind the existing `StorageBackend` port; core sync logic names no provider.
- **P8 (amended):** the cloud copy is the only backup; daily sync (in practice every 15 minutes), a 48-hour
  staleness warning and a monthly automated drill stay. Recovery through the UI ("install → restore from cloud
  storage with the recovery key → run") lands with `cloud-sharing-lease`; P8's alpha clause says so.
- **P13 (amended):** business records stay in the live data for 7 years and the cloud copy mirrors it; there
  is no 7-year point-in-time history any more, only the provider's own version history.
- **P14 (amended):** no host folder or sync client is needed; the Proton CLI runs inside the image.
- **P15:** each instance writes only under its own `instances/<id>/`; the lease itself is the next change.
- **VLT / P14:** the Proton session and Google tokens live only in the vault and in memory.

## Impact

- Code: new `adapters/storage/google_drive.py`, `adapters/storage/proton_drive.py`, an egress proxy for helper
  programs, `core` sync, generation and drill logic; removal of `adapters/restic.py`, `core/backup.py`,
  `ports/backup.py`, the backup pages and the restore wizard pages.
- Image: drops restic, adds the Proton Drive CLI (pinned, checksum-verified). Python deps:
  `google-api-python-client`, `google-auth`.
- Launcher (both forms): `--backup` and the `backup` settings key go away; an old `backup=` line is ignored.
- Docs: constitution v1.6, ADR 0017 (new), ADRs 0003 (superseded), 0004, 0005, 0007 (amended),
  `docs/runbooks/restore.md`, the site feature text, `docs/capabilities.md` (BAK retired).
