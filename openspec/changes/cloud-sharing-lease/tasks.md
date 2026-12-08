# Tasks: cloud-sharing-lease

## 1. Lease rules in core
- [ ] 1.1 `core/lease.py`: claim comparison, liveness, version-vector descent and fork detection; manifest version 3 with `descends_from`, reading version 2. Tests tagged `SHR-002.b`, `SHR-007.b`, `SHR-008.a` (unit, property-based for descent)
- [ ] 1.2 `ports/lease.py`: `Lease` states `holder`, `claiming`, `reader`, `forked`; `PermanentLease` stays for instances without cloud storage. Test tagged `STO-003.a`

## 2. Drivers
- [ ] 2.1 `CloudDriver.vaults()` on `google_drive` and `proton_drive` and their fakes; contract test for listing vault folders only. Test tagged `SHR-001.e`

## 3. Lease loop and sync
- [ ] 3.1 `autodo/sharing.py`: claim with settle window, heartbeat, release (publish first), resume after restart, lease file per instance. Tests tagged `SHR-002.a`, `SHR-002.c`, `SHR-003.a`, `SHR-003.b`, `SHR-009.a`
- [ ] 3.2 Reader import (database and objects, verified, swapped in) from the lease loop and the reader's `sync`. Tests tagged `SHR-004.a`, `STO-008.d`, `SHR-007.a`
- [ ] 3.3 Retention keeps other instances' and set-aside objects. Tests tagged `STO-009.b` (and `STO-009.a` still passing)
- [ ] 3.4 Layout with the lease file. Tests tagged `STO-007.a`, `STO-007.b`

## 4. Read-only view, handover, takeover, forks
- [ ] 4.1 Refusal middleware, read-only database on readers, banner on every page; jobs gated. Test tagged `SHR-004.b`
- [ ] 4.2 Handover request, `Hand over`, lapse after one hour. Tests tagged `SHR-005.a`, `SHR-005.b`
- [ ] 4.3 Stale takeover with confirmation. Tests tagged `SHR-006.a`, `SHR-006.b`
- [ ] 4.4 Fork view, picking a branch, set-aside copies, confirmed deletion. Tests tagged `SHR-008.a`, `SHR-008.b`, `SHR-008.c`
- [ ] 4.5 Tied connections: used only on their instance while holding; removal after confirmation. Tests tagged `SHR-010.a`, `SHR-010.b`

## 5. Setup: using existing data
- [ ] 5.1 Wizard first choice; sign-in, vault folder list, unlock by login or recovery key, staged download and verification, nothing kept on failure. Tests tagged `SHR-001.b`, `SHR-001.c`, `SHR-001.d`, `SHR-001.f`, `CFG-001.b`, `CFG-001.c`
- [ ] 5.2 Browser test of the restore round trip (P8) and of a fresh setup with the new first step. Tests tagged `SHR-001.a`, `CFG-001.a`

## 5b. Replacing this computer's data
- [ ] 5b.1 `Cloud storage` page action: pick another vault, unlock, acknowledgement for changes in no cloud copy, staged download, swap. Tests tagged `SHR-011.a`, `SHR-011.b`, `SHR-011.c`, `SHR-011.d`

## 6. Pages and warnings
- [ ] 6.1 `Cloud storage` page: lease, instances, branches, actions; health page lease text. Tests tagged `STO-003.b`, `CFG-006.d` (and `CFG-006.a`–`c` still passing)
- [ ] 6.2 Reader staleness warning. Test tagged `STO-012.c`

## 7. Docs
- [ ] 7.1 Amend ADR 0007 (D1, D2, D4, D8, same account) and ADR 0017 (restore delivered); `docs/runbooks/restore.md` and `docs/runbooks/cloud-storage.md`; mark `platform/shared-data` living in `docs/capabilities.md`; changelog fragment

## 8. Gate
- [ ] 8.1 Run `uv run python -m tools.gate`; every gate passes
