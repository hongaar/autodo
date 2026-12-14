## ADDED Requirements

### Requirement: ARC-023 Folders
Each scope SHALL have a tree of folders made by filing (ARC-007 to ARC-009), at most 3 deep, with names of 1 to 80 characters unique among siblings ignoring case. Every document SHALL sit in one folder of its own scope, or in its root, shown as `Unsorted`. A folder, other than a subject's, that a move or removal of a document leaves empty SHALL be removed, and so SHALL its emptied parents; undoing brings them back.

#### Scenario: ARC-023.a A move empties a folder
- **GIVEN** the folder `Insurance / Travel` holding one document, and `Insurance` holding nothing else
- **WHEN** `alex` moves the document to `Housing`
- **THEN** neither `Insurance / Travel` nor `Insurance` SHALL exist, and after `alex` undoes the move both SHALL exist again with the document in `Insurance / Travel`

#### Scenario: ARC-023.b A folder that still holds something stays
- **GIVEN** the folder `Insurance` holding two documents
- **WHEN** `alex` removes one of them
- **THEN** `Insurance` SHALL remain with the other document

### Requirement: ARC-024 Supersedes
`document.extract_fields` SHALL see the title, type and date of the 10 newest documents of the scope with the same counterparty, and MAY answer which one the new document supersedes. `archive.file` SHALL then link the new one `supersedes` the old one. When both are contracts, the old `contract.end_date` fact SHALL be replaced by the new one (TSK-005). A superseded document SHALL name its successor and be left out of the archive's lists unless asked.

#### Scenario: ARC-024.a A renewed contract supersedes the old one
- **GIVEN** the contract `Energy contract 2026` with an open todo `Decide on renewal: Energy contract 2026`, and a fake model that answers it is superseded
- **WHEN** the contract `Energy contract 2027` of the same counterparty is filed
- **THEN** it SHALL be linked `supersedes` the old one, the old one SHALL name its successor, and the old renewal todo SHALL be done

#### Scenario: ARC-024.b Superseded documents are hidden
- **GIVEN** a contract superseded by a newer one
- **WHEN** the archive lists the documents, and then lists them with superseded documents
- **THEN** the old contract SHALL first be hidden and then listed as superseded

### Requirement: ARC-025 Moving and removing a paper
The Papers API SHALL move a paper within its area, to an existing folder or one new folder as filing may (ARC-008), as a correction (ARC-008.c), and remove it through `archive.remove` (ARC-012) with undo. An opened paper SHALL offer `Move` (a folder, a subfolder or a new folder) and `Remove`, or, for a business record before its keep-until date, say until when it is kept. A move and a removal SHALL each leave a done line with `Undo`.

#### Scenario: ARC-025.a Moving into a new folder
- **GIVEN** the paper `Eneco, bill for November` in `Household` under `Bills / Energy`
- **WHEN** `alex` opens it, presses `Move`, picks `Bills`, types the new folder `Water` and moves it
- **THEN** it SHALL sit in `Bills / Water`, the screen SHALL show `Moved to Bills, Water.` with `Undo`, and its scope SHALL get an episode `corrected`

#### Scenario: ARC-025.b Removing a paper, and undoing it
- **GIVEN** a letter in `Household`
- **WHEN** `alex` opens it, presses `Remove`, and then presses `Undo`
- **THEN** it SHALL first no longer be listed, with a done line naming it, and then be listed again in its folder

#### Scenario: ARC-025.c A business record says until when it is kept
- **GIVEN** today is `2026-12-09` and an invoice dated `2026-12-01`
- **WHEN** `alex` opens it
- **THEN** the screen SHALL say it is kept until `31 Dec 2033` and offer no `Remove`, and removing it through the API SHALL be refused naming that date

#### Scenario: ARC-025.d A move to no possible place is refused
- **GIVEN** a paper in `Household` under `Housing`, and the folder `Insurance / Travel / Europe`
- **WHEN** the Papers API is asked to move it to `Insurance / Travel / Europe / Spain`, or to `Pets / Dogs` where there is no `Pets`
- **THEN** it SHALL be refused and the paper SHALL stay where it was

## REMOVED Requirements

### Requirement: ARC-006 Folders
**Reason**: People no longer create, rename, move or remove folders by hand; filing shapes the tree and empty folders tidy themselves.
**Migration**: ARC-023.

### Requirement: ARC-011 Supersedes
**Reason**: People no longer set or clear a supersedes link by hand; filing sets it.
**Migration**: ARC-024.
