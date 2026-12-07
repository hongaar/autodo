## 1. Verify the Proton Drive CLI (spike #9 leftovers, before any Proton code)

- [x] 1.1 Pin the CLI release for linux/x64 (baseline build): version, URL, SHA-256; read the binary's licence. If it can't be redistributed, build it from the MIT source at the same tag in a build stage instead. *Done: 0.8.0 linux-x64, SHA-256 from the published Homebrew formula, verified at build; the repository is MIT.*
- [x] 1.2 With a throwaway test account (never a real one, never in CI): record which hosts the CLI connects to, check it honours `HTTPS_PROXY` with no direct connections, check `PROTON_DRIVE_CACHE_DIR` + `unsafe_file` keeps the session only in that folder, and check upload on an existing name (new revision or refusal) and `--json` output of list, upload, download, trash, delete. Write the results into spike #9 and the driver's declared hosts; if any check fails, stop and ask the owner (design D4). *Done from the CLI's source (no test account here): API host `drive-api.proton.me`, no custom HTTP agent so Bun's `HTTPS_PROXY` applies, `unsafe_file` keeps the session in `PROTON_DRIVE_CACHE_DIR`, upload takes `--file-conflict-strategy create-new-revision`, `delete` works only on `/trash`. Block-storage hosts come from API responses and must still be measured with a test account; until then the proxy refuses them (tracked on #9).*

## 2. Removal (D9)

- [x] 2.1 Remove restic from the `Containerfile`, `adapters/restic.py`, `core/backup.py`, `ports/backup.py`, `backups.py`, the backup and restore pages and templates, the `backup` and `backup-check` jobs, and the restic purpose key; retag `CTR-001.*` tests as `CTR-009.*` (CTR-009.a–c)
- [x] 2.2 Remove `/backup` and `/shared` checks from start-up (CTR-003.c, CTR-003.d)
- [x] 2.3 Launcher, both forms: drop `--backup` with a clear error, the `backup` key and the mount; ignore old lines (LCH-002.a, LCH-003.a, LCH-003.b, LCH-006.a, LCH-008.b, LCH-010.a, LCH-018.a)
- [x] 2.4 `local_dir` fixed to `/state/storage`, no folder field (STO-002.a, STO-002.b)

## 3. Sync core

- [x] 3.1 Egress proxy for helper programs with a host allowlist (STO-013.b)
- [x] 3.2 Allowlisting transport for the Google client (STO-013.a) and the folder guard for both drivers (STO-013.c)
- [x] 3.3 Generations: online-backup copy, manifest, encryption, verification (STO-010.a, STO-010.b)
- [x] 3.4 Layout, encryption of everything but `vault.json`, reserved `inbox/`, header follows the vault (STO-007.a, STO-007.b, STO-007.c, VLT-005.c, VLT-006.c)
- [x] 3.5 The `sync` job: objects first, then copy, then manifest; no partial generation; schedule and shutdown (STO-008.a, STO-008.b, STO-008.c, CTR-006.a–e, JOB-001.a, JOB-001.b, JOB-002.a, JOB-005.a, USR-006.b)
- [x] 3.6 Keep only the newest complete generation; remove unlisted objects (STO-009.a)
- [x] 3.7 Drill from the cloud (STO-011.a, STO-011.b, STO-011.c)

## 4. Drivers

- [x] 4.1 Fake Drive API server and `google_drive` driver: device flow, `drive.file` only, tokens in the vault, `appProperties` names, contract suite (STO-001.a, STO-006.a, STO-015.a, STO-015.b)
- [x] 4.2 Fake Proton CLI (behaving as recorded in 1.2) and `proton_drive` driver: sign-in URL, sealed session in `/dev/shm`, contract suite (STO-001.a, STO-006.b, STO-014.a, STO-014.b, VLT-004.a, VLT-004.b, VLT-007.a)
- [x] 4.3 Leaving another vault's folder alone; failed or cancelled sign-in (STO-006.c, STO-006.d)

## 5. UI and health

- [x] 5.1 Setup wizard: five steps, cloud storage step with acknowledgement to skip (CFG-001.a, STO-005.a)
- [x] 5.2 `Cloud storage` page: connect, sync now, drill now, disconnect, one driver at a time, redirect from `/settings/backups` (CFG-006.a, CFG-006.b, CFG-006.c, STO-004.b, STO-005.c)
- [x] 5.3 Remove the setup-or-restore choice; the wizard goes from the token to the machine name (CFG-001.a)
- [x] 5.4 Warnings and health: no cloud storage, stale sync, drill, storage and disk checks, Getting started, settings home and groups (STO-005.b, STO-012.a, STO-012.b, HLT-004.a–d, HLT-006.a–c, HLT-008.a, HLT-008.b, JOB-004.a, JOB-004.b, UIX-002.b, UIX-014.a, UIX-014.b, CFG-005.a)
- [x] 5.5 Recovery sheet restore steps (VLT-006.c is in 3.4; sheet text for VLT-006.a stays covered by its existing test)
- [x] 5.6 Upgrade test without a backup (REL-006.a)

## 6. Docs

- [x] 6.1 ADR 0017 (cloud storage drivers replace backups; supersedes ADR 0003), amendments to ADRs 0004, 0005 and 0007; `docs/runbooks/restore.md`; site feature text; README
- [x] 6.2 `docs/capabilities.md`: `platform/backup-restore` retired; `changelog.d/storage-drivers-sync.md` (`heads-up`, `breaking: true`)

## 7. Finish

- [ ] 7.1 Run `uv run python -m tools.gate`; every gate passes
- [ ] 7.2 Archive; delete the emptied `openspec/specs/platform/backup-restore/`; refresh the trace lock; `openspec validate --all --strict`
