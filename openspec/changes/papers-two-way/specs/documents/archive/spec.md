## REMOVED Requirements

### Requirement: ARC-015 The copy is one-way
**Reason**: The copy is no longer one-way; ARC-033 says how changes there come back.
**Migration**: None before v1.0.0.

## MODIFIED Requirements

### Requirement: ARC-016 Choosing the place says what it means
Setting `papers.copy_to` to a place SHALL first say that the copy there is not encrypted, that the encrypted backup stays the only backup, and that changes made there come back into autodo, and SHALL be audited. A service not connected or without the `papers` ability SHALL be refused. `nowhere` SHALL ask whether to leave the copies or remove the files autodo wrote. Disconnecting the service that keeps the papers SHALL set it to `nowhere` and leave the files.

#### Scenario: ARC-016.a Picking a place
- **WHEN** a user sets `papers.copy_to` to `google_drive`, with Google Drive connected, through `PUT /api/settings/papers.copy_to` without confirming, then with confirming
- **THEN** the first SHALL be refused with the code `confirm_unencrypted` and change nothing, and the second SHALL set it and record it in the audit log

#### Scenario: ARC-016.b Turning it off
- **GIVEN** a copy in `/papers` that autodo wrote, and `notes.txt` put there by a test
- **WHEN** a user sets `papers.copy_to` to `nowhere` and chooses to remove the copies
- **THEN** every file autodo wrote SHALL be gone, `notes.txt` SHALL remain, and the audit log SHALL record the change

#### Scenario: ARC-016.c Disconnecting the place
- **GIVEN** papers kept in a fake Google Drive, and Proton Drive not connected
- **WHEN** a user sets `papers.copy_to` to `proton_drive`, then disconnects Google Drive
- **THEN** the first SHALL be refused with the code `unknown`, and after the disconnection `papers.copy_to` SHALL be `nowhere`, the files in Google Drive SHALL remain, and the audit log SHALL record it

## ADDED Requirements

### Requirement: ARC-033 Changes in the copy come back
Before each update of the copy (ARC-014), the instance SHALL list the place (STO-025), apply what changed there since the last update (ARC-034 to ARC-037), then write. A file autodo wrote whose bytes changed SHALL come in as a new paper there that supersedes the old one (ARC-024), and SHALL NOT be overwritten. It SHALL never change or remove a file it did not write, nor read or write the top `Inbox` folder (INB-003); an area named `Inbox` gets `Inbox (area)`.

#### Scenario: ARC-033.a A file put in an area folder is taken in
- **GIVEN** a copy in `/papers` and the synthetic PDF `Water bill.pdf` that a test put in `/papers/Household/Bills`
- **WHEN** the next update runs
- **THEN** `Household` SHALL hold a paper `Water bill` in `Bills`, made from an `inbox_file` item with origin `cloud folder`, no `scope.assign` call SHALL have been made, a folder answered by `document.extract_fields` SHALL be ignored, and `/papers/Household/Bills/Water bill.pdf` SHALL be unchanged

#### Scenario: ARC-033.b An area named Inbox
- **GIVEN** a document filed in an area named `Inbox`
- **WHEN** the copy is updated
- **THEN** it SHALL be written under `Inbox (area)/`, and nothing SHALL be written under `Inbox/`

#### Scenario: ARC-033.c An edited file supersedes the original
- **GIVEN** a copy in `/papers` holding `Household/Bills/Energy/Eneco November.pdf`
- **WHEN** a test writes other bytes to that file and the next update runs
- **THEN** a new paper SHALL sit in `Bills / Energy` with those bytes, linked `supersedes` the original, the file SHALL still hold the test's bytes, and the original SHALL no longer be in the copy

### Requirement: ARC-034 A file moved or renamed in the copy
A file autodo wrote that is found elsewhere in the copy, by the place's id for it or, without one, by the same size and sha256, SHALL move its paper to that folder of its area as a correction (ARC-008.c), its title taking the new file name without the extension. Missing folders SHALL be made, at most 3 deep (ARC-023); a deeper file goes in the third. Each change from the copy SHALL be an action of `job:paper-copy` with a reason naming the place.

#### Scenario: ARC-034.a A file moved in the copy
- **GIVEN** the paper `Eneco November` in `Household` under `Bills / Energy`, copied to `/papers`
- **WHEN** a test moves its file to `/papers/Household/Contracts/Energy/` and the next update runs
- **THEN** the paper SHALL sit in `Contracts / Energy`, its scope SHALL get an episode `corrected`, the action log SHALL hold an applied move by `job:paper-copy`, and no file SHALL be at its old place in `/papers`

#### Scenario: ARC-034.b A file renamed in the copy
- **GIVEN** the paper of ARC-034.a in a fake Google Drive's papers folder
- **WHEN** its file is renamed `Eneco 2026-11.pdf` there and the `paper-copy` job runs
- **THEN** the paper's title SHALL be `Eneco 2026-11`, and Google Drive SHALL have received no upload of it

### Requirement: ARC-035 A file removed from the copy
A file autodo wrote that is gone from the copy SHALL remove its paper through `archive.remove` (ARC-012). When that is refused, the file SHALL be written back and Today SHALL show one problem naming the paper and its keep-until date.

#### Scenario: ARC-035.a A file removed from the copy
- **GIVEN** a letter in `Household` copied to a fake Proton Drive CLI without node ids
- **WHEN** its file is deleted there and the `paper-copy` job runs
- **THEN** the letter SHALL no longer be listed, the action log SHALL hold an applied `archive.remove` by `job:paper-copy` that can be undone, and the CLI SHALL have been asked for no upload of it

#### Scenario: ARC-035.b A business record is kept
- **GIVEN** today is `2026-12-09`, an invoice dated `2026-12-01` copied to `/papers`
- **WHEN** a test deletes its file and the next update runs
- **THEN** the invoice SHALL still be listed, its file SHALL be in `/papers` again, and Today SHALL show one problem saying it is kept until `31 Dec 2033`

### Requirement: ARC-036 A new file in the copy
A file autodo did not write SHALL be taken in once as an `inbox_file` item (INB-001) and filed in the area and folder it sits in, whatever the model answers. At the top of the copy, outside every area's folder, it SHALL be placed and filed as from the Inbox folder (INB-004).

#### Scenario: ARC-036.a A new file at the top goes the Inbox way
- **GIVEN** a copy in `/papers`, the default scope `Household`, and a fake model that answers folder `Insurance`
- **WHEN** a test puts `policy.pdf` in `/papers` and the next update runs
- **THEN** a paper SHALL sit in `Household` under `Insurance`, and a second update SHALL take nothing more in

### Requirement: ARC-037 A top folder that is no area
A file under a top folder of the copy that is no area's SHALL make no area and rename none. A paper moved there SHALL stay where it was and be written back, a new file there SHALL be left alone, and Today SHALL show one problem naming the folder.

#### Scenario: ARC-037.a A top folder that is no area
- **GIVEN** the area `Household` only, and the paper `Eneco November` copied to `/papers`
- **WHEN** a test renames `/papers/Household` to `/papers/Home` and the next update runs
- **THEN** there SHALL be no area `Home`, `Household` SHALL keep its name and papers, the copy SHALL be under `/papers/Household` again, `/papers/Home` SHALL be left alone, and Today SHALL show one problem naming `Home`

### Requirement: ARC-038 When the app and the copy disagree
When a paper changed both in the app and in the copy since the last update, the app SHALL win: the change in the copy SHALL be dropped and the copy written as the app has it. An action of `job:paper-copy` SHALL be put back like any other (ACT-005), and the next update SHALL write the copy to match.

#### Scenario: ARC-038.a The app wins
- **GIVEN** the paper `Eneco November` in `Bills / Energy`, copied to `/papers`
- **WHEN** `alex` moves it to `Housing` in the app, a test moves its file to `/papers/Household/Contracts/`, and the next update runs
- **THEN** the paper SHALL sit in `Housing`, its file SHALL be at `/papers/Household/Housing/Eneco November.pdf`, and nothing SHALL be at `/papers/Household/Contracts/`

#### Scenario: ARC-038.b Putting a change back
- **GIVEN** the paper of ARC-034.a moved to `Contracts / Energy` by `job:paper-copy`
- **WHEN** `alex` presses `Put it back` on that action in What I did, and the next update runs
- **THEN** the paper SHALL sit in `Bills / Energy` again, and its file SHALL be at `/papers/Household/Bills/Energy/Eneco November.pdf`
