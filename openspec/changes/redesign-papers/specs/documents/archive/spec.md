## ADDED Requirements

### Requirement: ARC-014 Folders across areas
The Papers API SHALL return the top-level folders (ARC-006) of the areas in view as tiles with the number of papers in them and below them, for the year chosen. With more than one area in view, folders with the same name at the same place in different areas SHALL be one tile, with the counts added up. A folder SHALL return its subfolders the same way, and the name of its parent.

#### Scenario: ARC-014.a Bills in two areas are one tile
- **GIVEN** the folder `Bills` with 3 papers of 2026 in `Household` and the folder `bills` with 2 papers of 2026 in `Business`
- **WHEN** the Papers API lists the folders for all areas and 2026
- **THEN** there SHALL be one tile `Bills` with the count 5

#### Scenario: ARC-014.b A subfolder knows its parent
- **GIVEN** the folder `Bills` with the subfolder `Energy`
- **WHEN** the Papers API returns `Energy`
- **THEN** it SHALL name `Bills` as its parent

### Requirement: ARC-015 The year switch
A paper's year SHALL be the year of its date, or of the day it was filed when it has none. The Papers API SHALL take a year: the current one, the one before, `older` for every year before that, or none for all years. Without a year it SHALL count and list all years. The screen SHALL start at the current year, and pressing the chosen year again SHALL show all years.

#### Scenario: ARC-015.a Older
- **GIVEN** today is `2026-12-09` and papers dated `2026-03-01`, `2025-06-20` and `2023-01-10`, and one without a date filed on `2026-12-08`
- **WHEN** the Papers API lists `2026`, `2025` and `older`
- **THEN** `2026` SHALL hold the first and the undated one, `2025` the second, and `older` the third

### Requirement: ARC-016 Just in
The Papers API SHALL return the papers filed in the last 7 days in the areas in view, newest first, at most 5, each with its title, its folder, its area and one fact (amount, or the date it is about).

#### Scenario: ARC-016.a The newest papers
- **GIVEN** today is `2026-12-09` and 7 papers filed since `2026-12-03`, and one filed on `2026-11-20`
- **WHEN** the Papers API returns Just in
- **THEN** it SHALL list the 5 newest of the 7, newest first, and not the one of `2026-11-20`

### Requirement: ARC-017 Adding a paper
A user SHALL be able to add a file on Papers. It SHALL go into the file inbox as an upload (INB-001) in the area in view, or in all areas the user's first area, and be filed as every inbox file is. The API SHALL report its state, `reading` and then `filed` with its folder, or `duplicate` naming the earlier paper, or `failed` with an error code.

#### Scenario: ARC-017.a Reading, then filed
- **GIVEN** a fake model that reads a synthetic PDF as a bill from `Eneco` for folder `Bills/Energy`
- **WHEN** `alex` adds it on Papers with `Household` in view
- **THEN** its state SHALL first be `reading`, and then `filed` in `Household`, `Bills/Energy`

#### Scenario: ARC-017.b The same file twice
- **GIVEN** the paper of ARC-017.a
- **WHEN** `alex` adds the same file again
- **THEN** its state SHALL be `duplicate`, naming the first paper, and nothing SHALL be filed again

### Requirement: ARC-018 A paper, opened
The Papers API SHALL return for one paper: its file to show in the browser, what was read in it (type, who, amount, dates) with which of those a user corrected, the items it is linked to (the mail it came from, the payments that pay it, REC-001), and where it was put and why: area, folder and the reason of the filing action. Correcting a field SHALL work as on the document's page (ARC-005).

#### Scenario: ARC-018.a Opened and corrected
- **GIVEN** the paper `Eneco, bill for November` read as `€ 142,10`, filed from a mail and paid by one transaction
- **WHEN** `alex` opens it and corrects the amount to `€ 124,10`
- **THEN** the answer SHALL have held the amount, the mail, the payment, the folder and the reason, and after the correction the amount SHALL be `€ 124,10`, marked corrected, with an episode `corrected`

### Requirement: ARC-019 The Papers screen
The new frontend SHALL have a Papers place: `Add a paper` with its result right under it, the folders as tiles with counts, the year switch, and Just in. A folder SHALL show its subfolders as outlined tiles, its papers, the year switch, and a way back that names its parent. Its find field SHALL search in papers (SRH-014).

#### Scenario: ARC-019.a Into a folder and back
- **GIVEN** the synthetic world
- **WHEN** a user opens Papers, presses the tile `Bills`, then `Energy`, opens a paper, closes it and goes back
- **THEN** `Energy` SHALL show its papers and a way back named `Bills`, the paper SHALL open in place, and going back SHALL show `Bills` with its subfolders
