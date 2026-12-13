## MODIFIED Requirements

### Requirement: SHR-004 Read-only view on a reader
An instance without the lease SHALL show the newest complete generation, importing a newer one within five minutes. It SHALL refuse every change to shared data, an API request with `423` and the code `read_only` (API-002), and its sharing state SHALL be `Read-only: <user> is making changes on <machine> since <time>, last seen <time>`. Logging in and out, and the sharing actions under `/api/office/sharing` (SHR-012 to SHR-014), SHALL stay possible. No job but the import SHALL run on a reader.

#### Scenario: SHR-004.a A reader follows the holder
- **GIVEN** a holder `alex-laptop` and a reader `sam-laptop`
- **WHEN** `alex` adds a todo on the holder and the holder publishes a generation
- **THEN** within five minutes the todo SHALL be on the reader, and the reader's sharing state SHALL name `alex` and `alex-laptop`

#### Scenario: SHR-004.b Changes are refused on a reader
- **GIVEN** a reader
- **WHEN** a user answers a card, changes a setting, adds a login or uses the recovery, and the `mail-sweep` job is due
- **THEN** each change SHALL be refused with `423` and the code `read_only`, the database and the local store SHALL be unchanged, and no `mail-sweep` run SHALL start

## ADDED Requirements

### Requirement: SHR-012 Who makes the changes, in Connections
Once another computer's lease state is in the cloud folder, the Papers and backups group (CFG-011) SHALL show who makes the changes, with at most one action: on the holder `Changes are made here`, or `Hand over` naming who asks (SHR-005); on a reader `Read-only here` naming the user and machine, with `Ask to take over` and then `Withdraw`, or `Take over` when the holder was not seen for the time to live, asking first (SHR-006). Alone, the row SHALL not be shown.

#### Scenario: SHR-012.a Asking and handing over
- **GIVEN** a holder `alex-laptop` and a reader `sam-laptop`
- **WHEN** `sam` presses `Ask to take over` on `sam-laptop`, and `alex` presses `Hand over` on `alex-laptop`
- **THEN** `sam-laptop`'s row SHALL first say `Read-only here` naming `alex` and `alex-laptop`, then that `sam` asked; `alex-laptop`'s row SHALL say that `sam` asks from `sam-laptop`; and after the handover `sam-laptop` SHALL hold the lease

#### Scenario: SHR-012.b Taking over asks first
- **GIVEN** a reader whose holder was not seen for the time to live
- **WHEN** a user presses `Take over` without confirming, and then confirms
- **THEN** the first SHALL be refused with the code `confirm` and change nothing, and after the second the reader SHALL claim the lease

#### Scenario: SHR-012.c Alone
- **GIVEN** an instance syncing to cloud storage that no other computer uses
- **WHEN** a user opens Connections
- **THEN** the Papers and backups group SHALL have no row about who makes the changes

### Requirement: SHR-013 Two versions, in Connections
While the data has two versions (SHR-008), the row SHALL say so with `Choose one`, whose sheet lists each version with its machine, user, time of the last change and its numbers of papers, mails and payments. Choosing one SHALL resolve the fork; then the row SHALL say which was chosen and offer `Delete the other version`, which asks first.

#### Scenario: SHR-013.a Choosing a version
- **GIVEN** the fork of SHR-008.a
- **WHEN** `sam` opens Connections on `sam-laptop` and chooses `sam-laptop`'s version
- **THEN** the sheet SHALL first list both versions with their machines and numbers, and afterwards `sam-laptop` SHALL hold the lease and the row SHALL offer `Delete the other version`

#### Scenario: SHR-013.b Deleting the other version
- **GIVEN** a version set aside on `sam-laptop`
- **WHEN** a user deletes it from the row and confirms
- **THEN** the set-aside copy SHALL be deleted (SHR-008.c) and the row SHALL no longer offer it

### Requirement: SHR-014 Using other data, from a service's sheet
A connected service's `Change` sheet SHALL offer `Use other data from <service>`, listing the account's other autodo data with its login names (SHR-011.d). Picking one SHALL ask for a login name and password of that data and, when changes here are in no cloud copy, say since when and need the acknowledgement of SHR-011.b. The replacement SHALL then run as in SHR-011, after which the person logs in to the new data.

#### Scenario: SHR-014.a Replacing from the sheet
- **GIVEN** the two vaults of SHR-011.a
- **WHEN** a user lists the other data from Google Drive's sheet and replaces with it as `kim`
- **THEN** the list SHALL hold the other vault with the login name `kim`, and afterwards the instance SHALL hold that vault's data

#### Scenario: SHR-014.b Unsaved changes need the acknowledgement
- **GIVEN** the two vaults of SHR-011.a and a change on this computer that no cloud copy holds
- **WHEN** a user replaces without the acknowledgement, and then with it
- **THEN** the list SHALL say there are unsaved changes, the first attempt SHALL be refused with the code `unsaved` and change nothing, and the second SHALL replace the data
