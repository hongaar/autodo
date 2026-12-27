## MODIFIED Requirements

### Requirement: ARC-007 Taxonomy bootstrap
When a document is filed in a scope without folders, the `archive` module SHALL ask the workload `archive.taxonomy` (profile `identifiers_and_entities`) for 3 to 12 top-level folder names from the scope's context and the top-level folder names of the other scopes (at most 50, each once ignoring case, without folders that stand for a subject), reusing such a name where it means the same, and request the tool `archive.folders` (effect `internal`, default `act_with_undo`) to create them before the document is filed. A scope with folders SHALL NOT be bootstrapped. An unsure answer SHALL create nothing.

#### Scenario: ARC-007.a Bootstrap in an empty scope
- **GIVEN** `Household` without folders, and a fake model that proposes `Insurance`, `Housing` and `Taxes`
- **WHEN** a policy is filed in `Household`
- **THEN** those 3 folders SHALL exist, the action log SHALL record one `archive.folders` action, and undoing it SHALL remove them and move the document to `Unsorted`

#### Scenario: ARC-007.b No bootstrap where folders exist
- **GIVEN** `Household` with the folder `Papers`
- **WHEN** a document is filed in `Household`
- **THEN** `archive.taxonomy` SHALL NOT be called and no folder SHALL be created other than one named by the filing (ARC-008)

#### Scenario: ARC-007.c Names of other areas are reused
- **GIVEN** `Household` with the folders `Insurance`, `Insurance / Travel` and one for the subject `Family car`, and `Example BV` without folders
- **WHEN** a document is filed in `Example BV`
- **THEN** the input of `archive.taxonomy` SHALL hold `Insurance` as a folder name of another area, and neither `Travel` nor `Family car`

### Requirement: ARC-017 Folders across areas
The Papers API SHALL return the top-level folders (ARC-023) of the areas in view as tiles with the number of papers in them and below them, for the year chosen. A folder that holds no paper of any year in the areas in view, in it or below it, SHALL NOT be a tile; it SHALL stay a place to move a paper to. With more than one area in view, folders with the same name at the same place in different areas SHALL be one tile, with the counts added up. A folder SHALL return its subfolders the same way, and the name of its parent.

#### Scenario: ARC-017.a Bills in two areas are one tile
- **GIVEN** the folder `Bills` with 3 papers of 2026 in `Household` and the folder `bills` with 2 papers of 2026 in `Business`
- **WHEN** the Papers API lists the folders for all areas and 2026
- **THEN** there SHALL be one tile `Bills` with the count 5

#### Scenario: ARC-017.b A subfolder knows its parent
- **GIVEN** the folder `Bills` with the subfolder `Energy`
- **WHEN** the Papers API returns `Energy`
- **THEN** it SHALL name `Bills` as its parent

#### Scenario: ARC-017.c An empty folder is no tile
- **GIVEN** `Household` with the folders `Bills`, holding one paper, and `Letters`, holding none
- **WHEN** the Papers API lists the folders, and then the places to move that paper to
- **THEN** the tiles SHALL hold `Bills` and not `Letters`, and the places SHALL hold `Letters`

#### Scenario: ARC-017.d A folder with papers of another year stays
- **GIVEN** the folder `Bills` with one paper of 2025 and none of 2026
- **WHEN** the Papers API lists the folders for 2026
- **THEN** there SHALL be a tile `Bills` with the count 0
