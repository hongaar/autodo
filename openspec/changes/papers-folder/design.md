## Context

The owner chose, on PR #209, to amend P1 so that First run's papers question can stay (docs/redesign/screens.md
§10). Papers are documents of the archive (`documents/archive`), kept as encrypted objects in the storage backend
and copied, encrypted, to cloud storage by the `sync` job (STO-007, STO-008).

## Goals / Non-Goals

**Goals**
- A readable, up-to-date copy of the papers in one place a user picked: the connected drive or a host folder.
- The smallest change to the constitution that allows it, said plainly to the user before it happens.

**Non-Goals**
- Reading anything back from the copy. Adding papers stays with the upload and the inbox (INB).
- A second backup or a restore from the copy (P8).
- Two places at once.

## Decisions

**A copy, not a new home.** The archive and its objects stay where they are, so search, extraction, retention
and the encrypted backup are untouched. The copy is derived and can be rebuilt at any time.

**Port and adapters.** A port `PapersFolder` (`ports/storage.py`) with `papers_put(path, bytes)`, `papers_remove(path)`
and `papers_fingerprint(path)`. Two
adapters: the cloud drivers with the `papers` ability (STO-017) and a plain folder at `/papers`. The archive core
computes the wanted set (`<area>/<folder path>/<name>.<ext>`) and asks the port for the difference; it imports
no adapter (P6). Name clashes get ` (2)`, ` (3)` like the archive's own folders. Area and folder names are made
safe for every file system (no `/`, `\`, `:` and control characters).

**What autodo wrote.** The instance records every path it wrote, with the hash of what it wrote and the
fingerprint the place gave back (size and change time, never the content), as one record in the database's
settings (`papers.copy_written`), so the copy needs no schema change. Only those paths are ever replaced or removed
(ARC-015); everything else in the folder is someone else's, and a wanted path that holds someone else's file gets
the next number instead. A recorded file whose fingerprint changed is written again.

**When.** `drive`: at the end of each `sync` run, by the lease holder (P15). `this_computer`: a `paper-copy` job
every minute while something changed, and once at start.

**The host folder.** The container sees `/papers` only when the launcher mounted it (LCH-022). First run and
Connections offer "a folder on this computer" with the folder's host path when `/papers` is mounted; otherwise
they show the one command, `autodo papers ~/autodo-papers`, and say that it restarts autodo. The launcher passes
the host path in `AUTODO_PAPERS_HOST_PATH` so the UI can name it.

**Setting.** `papers.copy_to`, kept by `PaperCopyService` with its rule: a place needs `confirm`, which the
frontend sends after showing the sentence that the copy is not encrypted, else the code `confirm_unencrypted`
(ARC-016). The settings store (#203) registers it and serves `PUT /api/settings/papers.copy_to`; joining the two
is wave 2 work (push.md §2).

**Data that leaves the machine.** With `drive`, the papers' original bytes go, unencrypted, to the user's own
drive, through the driver's declared hosts (STO-013). Nothing else changes.

## Risks / Trade-offs

- **Unencrypted papers in a cloud account** are as safe as that account. That is the trade-off the amendment
  accepts; ARC-016 makes sure it is a choice, made knowingly.
- **Google Drive's `drive.file` scope** lets autodo see only files it created, which fits: it never reads the
  folder.
- **A large first copy** can take a while on a slow link; it runs in the `sync` job's own time and does not hold
  up the encrypted generation.
