# Papers kept in any place, with the Inbox there

Part of #251 (second of three changes). The owner approved the plan and the prototype in the session (recorded on #251).

## Why
The readable copy of the papers can only go to the backup service, and the Inbox folder sits inside the encrypted
vault folder, which is not a place people open. The owner wants papers kept on any connected cloud storage, in a
folder they can rename, with the Inbox where the papers are, and no Inbox when papers stay inside autodo.

## What changes
- `papers.copy_to` is `nowhere`, `this_computer` or a connected service with the `papers` ability (`google_drive`,
  `proton_drive`), not only the backup service. The `paper-copy` job keeps it: every minute on this computer, as
  often as `sync` for a service.
- Each service's papers folder has a name, `autodo papers` by default, changed on its `Change` sheet.
- The Inbox is `Inbox` inside the papers folder: on a service with the `inbox` ability (Proton Drive), or in the
  folder on this computer. Papers kept only in autodo, or on Google Drive, have no Inbox folder: files are uploaded
  in the app. The copy never writes into `Inbox`.
- Connections shows where papers are kept, always, with `Change`: each service, `In a folder on your computer`
  (which names the launcher command when no folder is mounted) and `Not outside the autodo app`.
- Disconnecting the service that keeps the papers stops the copy and leaves the files.

## Constitution check
- P2: the copy stays opt-in and says it is not encrypted (ARC-016); nothing new leaves the instance.
- P3, P7: nothing in a papers or Inbox folder is deleted except files autodo wrote; changes are audited.
- P5: no new outbound host; the services are the ones already connected.
- P6: the sweep and the copy use the storage port's abilities only.

## Scenario IDs
- Modified: ARC-014 (text), ARC-014.a/b/c, ARC-015 (text), ARC-015.a, ARC-016 (text), ARC-016.a/b,
  STO-016 (text), STO-016.a/b, STO-017 (text), STO-017.a/b, INB-003 (text), INB-003.a/b/c/d
- Added: ARC-014.d, ARC-015.b, ARC-016.c, STO-017.c, INB-003.e, INB-003.f, STO-021.a, STO-021.b
