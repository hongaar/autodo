## Why
The readable copy of the papers (ARC-014) only goes one way. When a user moves, renames or removes a file there,
autodo writes its own copy back at the old place, so the user ends up with two copies and the app never learns
the change. A file the user drops into an area folder is ignored. Issue #399.

## What changes
- The `paper-copy` job reads the papers folder back before it writes: it lists the folder once, compares it with
  what autodo wrote, and applies what changed in the app, then writes the copy as before.
- A move or rename becomes the same move or rename in the app, as a filing correction (ARC-008.c).
- A removal (or a file dragged out of the papers folder) becomes `archive.remove` with undo; a business record
  before its keep-until date is refused, written back and named once on Today.
- An edited file comes in as a new paper in its folder that supersedes the original (ARC-024).
- A new file is taken in like an Inbox folder file (INB-001), but filed in the area and folder it sits in; one at
  the top of the papers folder goes the Inbox way.
- A top folder that is not an area makes no area and renames none: the paper stays, the copy puts it back.
- When a paper changed in the app and in the folder between two runs, the app wins.
- Each change is an action in the action log (actor `job:paper-copy`), shown in What I did with Put it back.
- The `papers` storage ability (STO-017) gains a listing of the papers folder with each file's size, change time
  and, where the service has one, a stable id.
- Google Drive's `drive.file` scope shows only files autodo made, so on Google new hand-dropped files do not come
  back; the papers row says so.

Owner's answers (2026-12-16, project thread: "as recommended"): app wins; removal applied with Put it back;
dragged out counts as removed; no new areas or area renames; an edit supersedes; ids where the driver lists
them, else size + sha256; wording only on screen, no prototype fork.

## Capabilities
- Modified: `documents/archive`: ARC-015 removed, ARC-016 modified, ARC-033 to ARC-038 added
- Modified: `platform/storage-backends`: STO-017 and STO-021 modified, STO-025 added

## Scenario IDs
| ID | |
|---|---|
| ARC-015.a, ARC-015.b | removed with ARC-015 (the copy is no longer one-way) |
| ARC-016.a to .c | requirement text modified (the confirm says changes come back); scenarios unchanged |
| ARC-033.a | added: a file put in an area folder is taken in |
| ARC-033.b | added: an area named Inbox (was ARC-015.b) |
| ARC-033.c | added: an edited file supersedes the original |
| ARC-034.a, .b | added: a file moved, a file renamed |
| ARC-035.a, .b | added: a file removed; a business record is kept |
| ARC-036.a | added: a new file at the top goes the Inbox way |
| ARC-037.a | added: a top folder that is no area |
| ARC-038.a, .b | added: the app wins; Put it back |
| STO-017.a | modified: the contract suite lists and reads, and checks ids across a move |
| STO-021.c | added: the papers row says changes come back |
| STO-025.a | added: Google Drive lists only its own files |

## Constitution check
- P2/P5 (privacy, data outside is encrypted): the papers folder is already an unencrypted place the user chose
  (ARC-016) with its unencrypted notice; reading it back brings the user's own files in, like the Inbox folder
  (INB-003). Nothing new leaves the machine. No new outbound host, no LLM egress beyond the normal filing of a
  new paper (the existing `document.extract_fields` path, through the name finder).
- P3/P7 (effects, accountable autonomy): every change picked up is an action with a reason in the action log
  and can be put back. Removals of business records before keep-until stay refused (P13).
- P8 (backups): the copy is still not a backup; the vault stays the only one.
- P10 (one writer): only the instance holding the write lease reads back, as it is the only one that writes.
No principle is violated.
