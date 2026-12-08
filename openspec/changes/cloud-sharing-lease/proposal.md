# cloud-sharing-lease

## Why
`storage-drivers-sync` (#127) made the cloud storage copy the only backup, but nothing can read it back: a lost
instance can't be restored through the UI, and a second computer can't use the same data. ADR 0007 decided how
several instances share one folder (a single-writer lease with a read-only view), and P15 requires it. This is
the second half of step 7c (#95, #142), and it unblocks sharing between laptops.

## What changes
- **Using existing data** (new `platform/shared-data`, SHR-001): setup asks first whether to start fresh or use
  existing data from cloud storage. The second path signs in, lists the account's autodo vault folders, unlocks
  the chosen one with the user's own login (joining) or with the recovery key and a new password (restoring),
  downloads the newest generation and its objects, verifies them, and only then keeps anything. This is the
  restore path P8 describes.
- **The write lease** (SHR-002 to SHR-007, SHR-009): claims with a settle window, a heartbeat, release (which
  publishes first), a read-only view on readers with a banner, handover requests, a confirmed takeover of a
  stale lease, and importing the newest data before changing anything. Manifests record which generation of
  each instance they descend from, so descent survives the "newest generation only" retention.
- **Forks** (SHR-008): two branches neither of which descends from the other stop changes on every instance; a
  user picks one, the other is set aside and kept until a user deletes it. Nothing is merged.
- **Replacing this computer's data** (SHR-011, owner answer Q77 B): the `Cloud storage` page can switch an
  instance that already has data to another vault of the same account, with a confirmation that says whether
  local changes are in no cloud copy. Nothing changes until the new data is verified.
- **Tied connections** (SHR-010): used only on their own instance while it holds the lease; elsewhere
  `not reachable here`, removable after confirmation.
- `platform/storage-backends`: MODIFIED STO-003 (the permanent lease only without cloud storage), STO-007 (lease
  state in the layout), STO-008 (a reader's `sync` imports), STO-009 (keep objects other instances or set-aside
  branches list), STO-012 (a reader warns when the holder stopped publishing).
- `platform/settings-ui`: MODIFIED CFG-001 (the first choice in setup) and CFG-006 (lease, instances and
  branches on the `Cloud storage` page).
- ADR 0007 and ADR 0017 get an amendment; `docs/runbooks/restore.md` describes the restore in the UI.

## Scenario IDs

| Capability | Added | Modified | Removed |
|---|---|---|---|
| `platform/shared-data` (new, living) | SHR-001.a–f, SHR-002.a–c, SHR-003.a–b, SHR-004.a–b, SHR-005.a–b, SHR-006.a–b, SHR-007.a–b, SHR-008.a–c, SHR-009.a, SHR-010.a–b, SHR-011.a–d | | |
| `platform/storage-backends` | STO-003.b, STO-008.d, STO-009.b, STO-012.c | STO-003.a, STO-007.a | |
| `platform/settings-ui` | CFG-006.d | CFG-001.a, CFG-001.b | |

Requirement texts of STO-003, STO-007, STO-008, STO-009, STO-012, CFG-001 and CFG-006 change; their other
scenarios keep their wording.

## Constitution check
- **P8 Recoverable by design:** delivers "restore from cloud storage in the UI with the recovery key". SHR-001.a
  is the automated restore round-trip test that P8 requires of every step from `v1.0.0`.
- **P15 One writer at a time:** implemented as ADR 0007 describes. Each instance writes only its own files,
  objects excepted (SHR-009); forks are shown and never merged, and no branch is deleted without a user's
  explicit choice (SHR-008).
- **P1 Local runtime:** no new outbound host. Sharing is between instances signed in to the same cloud account
  (owner answer Q75 A); sharing across accounts is spike #146. The lease, restore and joining use the connected driver's declared
  hosts only. Lease state and requests are encrypted by the vault; the provider sees only one more small file
  per instance and how often it changes.
- **P2, P5:** no real data; nothing goes to an LLM.
- **P11:** every change, import, takeover and fork choice is attributed to a user and the instance.
- **P14:** every lease action is in the UI. Lease timings are fixed (D4), so there is nothing to configure.
- **P3, P16:** no money movement, no new external effect (cloud writes were already part of `sync`).

No principle is violated, and the constitution text does not change.

## New outbound hosts or LLM egress
None. (Proton's block-storage hosts, #9, and the Google OAuth client, #137, are open from `storage-drivers-sync`
and unchanged by this change; the tests run against the fake drivers.)
