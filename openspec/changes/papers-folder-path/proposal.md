## Why

The readable copy of the papers in cloud storage always lands in `autodo/autodo papers` on Proton Drive and in
`autodo papers` on Google Drive, and a new name leaves the old folder behind. A user can't put the papers where
they keep their other documents, and two installs on one account (a test install and a real one) share one
folder. Issue #422.

## What Changes

- The papers folder of a cloud service is a **path from the top of the service**, one to five folder names
  separated by `/`, such as `Documents/Family papers`. The default is `autodo papers` at the top of the service
  (it was inside `autodo/` on Proton Drive).
- **Saving another path moves the folder** with everything in it (the copied papers, the Inbox folder and
  anything a user put there) to the new path, making the folders on the way. Nothing is deleted.
- A path at which a folder already exists, or that lies inside the vault folder or inside the papers folder
  itself, is refused and changes nothing. A failed move keeps the old path. The audit line names both paths.
- On Google Drive, autodo sees only folders it made (STO-015), so a folder on the path that the user made
  themselves is not found and a new one with the same name is made; the sheet says so.
- The setting lives on the papers row in Connections (`Change the folder`); the service's own `Change` sheet names
  its folders and links there.
- **The backup folder is chosen and moved the same way**, from the backup row's `Change the folder`. Its default
  stays `autodo/<vault id>` (Proton Drive) and `autodo-<vault id>` (Google Drive). The move is refused while
  another computer uses the same data, which would lose track of it. Setup's `Use your existing data` and
  `Use other data` take the path of a vault folder outside `autodo/`; Google Drive finds one anywhere.

## Capabilities

### Modified Capabilities

- `platform/storage-backends`: STO-017 (a path), STO-016.b (inbox folder at the new default path), new STO-022
  (moving the papers folder), STO-023 (the backup folder), STO-024 (finding a moved backup).

## Scenario IDs

- Modified: STO-016.b, STO-017.c
- Added: STO-022.a, STO-022.b, STO-023.a, STO-023.b, STO-024.a
- Removed: none

## Impact

- Constitution: P2 (privacy) and P3/P16 (effects). The move is a reversible effect on the user's own storage,
  inside the folders the driver already writes; nothing is deleted and each change is audited (P10). No
  principle is violated.
- No new outbound host and no LLM egress.
- Code: `ports/storage.py` (path check, move in the papers ability), `adapters/storage/google_drive.py`,
  `adapters/storage/proton_drive.py`, `cloud.py`, the folder API in `adapters/web/api/office.py`, the
  `Change` sheet in `frontend/src/screens/office/Connections.tsx`, its texts, the prototype and the gallery.
- No migration path (pre v1.0.0): stored settings keep a single name, which is a valid path.
