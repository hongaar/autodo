## MODIFIED Requirements

### Requirement: INB-003 The inbox folder
The inbox folder SHALL be `Inbox` in the place where papers are kept (ARC-014): the papers folder of a service with the `inbox` ability (STO-016), or the folder on this computer. While there is one and the inbox has a default scope, `inbox-sweep` SHALL take each file in it, at any depth except under `archive`, whose path and sha256 it has not taken before, then archive it (INB-007), and delete nothing there. Otherwise the sweep SHALL read nothing and record a `skipped` run saying why.

#### Scenario: INB-003.a Files in the folder are picked up
- **GIVEN** papers are kept in Proton Drive, the default scope is `Household`, and the inbox folder holds `Scan 12 March.PDF` and `bank/Statement Q1.xml`
- **WHEN** `inbox-sweep` runs
- **THEN** both files SHALL be `inbox_file` items with origin `cloud folder` and their paths, and the run SHALL be `succeeded` with a message naming 2 new files

#### Scenario: INB-003.b Known files and the archive are not taken again
- **GIVEN** a swept inbox folder whose `Scan 12 March.PDF` stayed in place because `inbox.archive` is `off`, and a file in `Inbox/archive`
- **WHEN** `inbox-sweep` runs again, then `Scan 12 March.PDF` is replaced with other content and `inbox-sweep` runs once more
- **THEN** the second run SHALL take nothing, the third SHALL take the new content as a new file, the file in `Inbox/archive` SHALL never be taken, and the driver SHALL have received no delete

#### Scenario: INB-003.c No folder without the ability
- **GIVEN** papers are kept in Google Drive
- **WHEN** `inbox-sweep` runs
- **THEN** the run SHALL be `skipped` saying the cloud storage that keeps the papers has no inbox folder

#### Scenario: INB-003.d No sweep without a default scope
- **GIVEN** papers are kept in Proton Drive and no default scope is chosen for the inbox
- **WHEN** `inbox-sweep` runs
- **THEN** it SHALL read nothing from the inbox folder and record a `skipped` run saying a default area for papers must be chosen (`papers.inbox_area`)

#### Scenario: INB-003.e The folder on this computer
- **GIVEN** papers are kept in a temporary folder mounted at `/papers`, a default scope, and `Scan.pdf` in `/papers/Inbox`
- **WHEN** `inbox-sweep` runs
- **THEN** `Scan.pdf` SHALL be taken with origin `cloud folder`, and then be at `/papers/Inbox/archive/Scan.pdf`

#### Scenario: INB-003.f Papers kept only in autodo
- **GIVEN** `papers.copy_to` is `nowhere` and Proton Drive is connected
- **WHEN** `inbox-sweep` runs
- **THEN** it SHALL read nothing from Proton Drive and record a `skipped` run saying papers are kept only in autodo, so files are uploaded in the app
