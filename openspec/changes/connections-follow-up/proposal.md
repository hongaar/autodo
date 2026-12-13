## Why

Connections in the new UI has dead ends. A mailbox or AI model can only be removed, not changed. Papers and
backups says `Needs you` without anything to do about it, both while no cloud storage is connected and when the
last copy failed. The Bank group shows a bare rule when there is no account, without saying how a bank gets
there.

## What Changes

- A mailbox or AI model row gets `Change`, which opens the same sheet as adding it, filled in. A password or key
  field left empty keeps the stored one; stored secrets are never sent to the browser.
- Papers and backups gets one action of its own in each `Needs you` state: `Keep a copy in the cloud` while no
  cloud storage is connected (the same sign-in as First run, in a sheet), and `Try again` when the last copy
  failed.
- The Bank group says, when empty, that a bank statement put in Papers is read, and that connecting a bank
  directly comes later.

## Capabilities

### Modified Capabilities
- `platform/settings-ui`: CFG-011 (requirement text; scenarios CFG-011.e, CFG-011.f, CFG-011.g and CFG-011.h added)
- `platform/storage-backends`: STO-018 (requirement text; STO-018.a modified; STO-018.c added)

## Impact

- API: `GET` and `PUT /office/connections/{connection}`, `GET` and `POST /office/connections/storage`; the
  storage action becomes `connect`, `make_backup` or `try_again`.
- Frontend: Connections screen and its texts.

## Constitution check

- P2/P5 (privacy, secrets): stored passwords and keys stay in the vault and never reach the browser; a new one
  is registered with the secret scrubber as when adding. Changes are written to the audit log by the existing
  connection services.
- P1 (no new outbound host): cloud sign-in uses the existing drivers and hosts of First run.
- No new LLM egress, nothing moves money. Violates no principle.
