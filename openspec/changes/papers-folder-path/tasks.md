## 1. Spec tests first

- [ ] 1.1 Contract test for STO-017.a extended with a move: nested file stays readable after `papers_move`
- [ ] 1.2 Test STO-017.c: Google Drive moves its folder to `Family/Papers`, no delete, audit names both paths
- [ ] 1.3 Test STO-022.a: Proton Drive CLI asked for the parents and one move, Inbox file found at the new path
- [ ] 1.4 Test STO-022.b: taken path, bad paths and paths inside the vault folder refused, nothing changed
- [ ] 1.5 Update STO-016.b test to the new default path
- [ ] 1.6 Tests STO-023.a, STO-023.b (backup folder move, refused while shared)
- [ ] 1.7 Test STO-024.a (Setup finds a vault folder by typed path)

## 2. Implementation

- [ ] 2.1 Path check and `papers_move` in the papers ability (`ports/storage.py`)
- [ ] 2.2 Proton Drive: papers at the top of My files, move
- [ ] 2.3 Google Drive: create at the path, move by parents
- [ ] 2.4 `cloud.py` moves, then saves; refusals as stable codes in the folder API
- [ ] 2.5 Backup folder path: settings, drivers, move under the sync lock, join by path
- [ ] 2.6 Folder sheets on the papers and backup rows, service sheet links: hint, refusals (`invalid`, `taken`), Google Drive note; texts en/nl; gallery; prototype

## 3. Gate

- [ ] 3.1 `uv run python -m tools.gate` passes
