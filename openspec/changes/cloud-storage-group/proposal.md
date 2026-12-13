# Cloud storage as its own group

Part of #251 (the first of three changes; the others are `papers-place-and-inbox` and `sharing-screens`).

## Why
Cloud storage can only be connected from the backup row, there is no way to disconnect it after setup, and only
one service can be connected at all. The owner approved a design (prototype "autodo design", Back office ›
Connections) where cloud storage works like AI services: you add services in their own group, and the backup
picks one of them. Connecting also hangs the sign-in card for minutes, because the first status poll does the
whole connect (open, header write, lease scan) while the page waits.

## What changes
- Connections gets a **Cloud storage** group: each connected service with its account, a `Change` sheet with
  `Disconnect`, and `Add cloud storage`. Each service can be connected once; Proton Drive and Google Drive can be
  connected at the same time.
- The **Backup** row in Papers and backups is always shown. It names the service the backup goes to, or says
  `No backup` (Needs you). `Change` picks any connected service, or none.
- Disconnecting a service removes its credentials and leaves its folder untouched. If the backup went there,
  there is then no backup until another service is chosen.
- Finishing a sign-in no longer blocks the status request: the connect runs in the background and the sheet
  says it is connecting.

## Constitution check
- P2 (privacy): credentials stay sealed in the vault, one sealed file per service; nothing new leaves the
  instance unencrypted.
- P5 (outbound hosts): no new host. The hosts are those the existing drivers declare (STO-013).
- P7 / P16 (effects): disconnecting deletes nothing in the cloud; every connect, disconnect and change of the
  backup target is in the audit log.
- One writer at a time (P13): the lease stays with the backup folder; changing the backup target starts the
  lease there, as connecting does today.
No principle is violated.

## Scenario IDs
- Modified: STO-004.b, STO-006 (requirement text), STO-018 (requirement text), STO-018.a, STO-018.b, STO-018.c,
  CFG-011 (requirement text), CFG-011.c
- Added: STO-018.d, STO-019.a, STO-019.b, STO-020.a
- Removed: none

No new outbound host or LLM egress.
