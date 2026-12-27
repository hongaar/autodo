## ADDED Requirements

### Requirement: ARC-041 Starter folders reuse names
`archive.taxonomy` (ARC-007) SHALL also receive the top-level folder names of the other scopes, at most 50, each once ignoring case, and be told to reuse one where it means the same. Folders that stand for a subject SHALL be left out.

#### Scenario: ARC-041.a Names of other areas are given
- **GIVEN** `Household` with the folders `Insurance`, `Insurance / Travel` and one for the subject `Family car`, and `Example BV` without folders
- **WHEN** a document is filed in `Example BV`
- **THEN** the input of `archive.taxonomy` SHALL hold `Insurance` as a folder name of another area, and neither `Travel` nor `Family car`

### Requirement: ARC-042 Empty folders are no tiles
A folder that holds no paper of any year in the areas in view, in it or below it, SHALL NOT be a tile (ARC-017). It SHALL stay a place to move a paper to (ARC-025).

#### Scenario: ARC-042.a An empty folder is no tile
- **GIVEN** `Household` with the folders `Bills`, holding one paper, and `Letters`, holding none
- **WHEN** the Papers API lists the folders, and then the places to move that paper to
- **THEN** the tiles SHALL hold `Bills` and not `Letters`, and the places SHALL hold `Letters`

#### Scenario: ARC-042.b A folder with papers of another year stays
- **GIVEN** the folder `Bills` with one paper of 2025 and none of 2026
- **WHEN** the Papers API lists the folders for 2026
- **THEN** there SHALL be a tile `Bills` with the count 0
