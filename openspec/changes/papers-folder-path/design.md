## Context

STO-017 keeps the readable copy of the papers in a folder of a connected cloud service. Proton Drive puts it at
`/my-files/autodo/<name>`, next to the vault folder; Google Drive at `<name>` in My Drive, found again by an app
property on the folder (`drive.file` only sees files autodo made). The stored setting is the folder name per
connected service (`papers` in the cloud settings). Renaming makes a new folder on Proton Drive and renames on
Google Drive.

## Decisions

- **One path setting, relative to the top of the service.** The stored `papers` value becomes a path. The check
  (in `ports/storage.py`, core-free) trims each part, refuses empty, `.`/`..`, leading or trailing dots, the
  characters `\ : * ? " < > |`, control characters, more than five parts or a part over 80 characters.
- **The papers ability gains `papers_move(path)`.** The driver moves its current papers folder to `path`, making
  the parents on the way, and raises a `FolderTaken` storage error when `path` already holds a folder. When the
  current folder doesn't exist yet it does nothing. Core (`cloud.py`) calls it before saving the new path, so a
  failure leaves the old path.
  - Proton Drive: `filesystem create-folder` for missing parents, then one `filesystem move <old> <parent>
    --name <last>`. No `trash` or `delete`.
  - Google Drive: the folder is found by its app property as today; parents along the path are looked up among
    folders autodo made (starting at `root`) and made when missing; then one `files.update` with `addParents`,
    `removeParents` and the new name. Creating the folder the first time also places it at the path.
- **Refused paths.** Inside the vault folder (Proton: `autodo/<vault id>`; Google: the vault folder's name), the
  current papers path itself, or a path under the current one (a move into itself).
- **Copy bookkeeping stays valid.** The copy records paths relative to the papers folder (ARC-015), so a move
  needs no rewrite; fingerprints don't change when a folder moves.
- **Inbox follows.** The Inbox folder lives inside the papers folder (STO-016), so it moves along and the inbox
  location shown in Connections follows the setting.

- **The backup folder** is stored per service next to the papers path (`backup`, empty = the driver's default).
  Drivers open the vault folder at that path; Google Drive keeps finding it by its app property. The move holds the
  sync lock, so no `sync` runs meanwhile, and is refused unless the sharing state is alone (SHR). `vaults()` keeps
  listing `autodo/`; a new `vault_at(path)` reads the vault header at a typed path (Proton Drive).

## Ports and adapters

Core sees only the `PapersFolder` protocol (`papers_put`, `papers_remove`, `papers_fingerprint`, `papers_move`).
Provider calls stay in the two drivers. No data leaves the machine beyond the provider calls the drivers already
make to their declared hosts.

## Risks

- Google Drive's `drive.file` can't see user-made folders: a path through one makes a second folder with the
  same name. The sheet's hint says so for Google Drive.
- A move of a big folder is one provider call on both services, so Save stays quick.
