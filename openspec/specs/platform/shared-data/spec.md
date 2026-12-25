# platform/shared-data Specification

## Purpose

Lets several instances use one vault through the same cloud storage folder safely: setup can use existing data from cloud storage to join or restore, one instance at a time holds the write lease while the others show the newest data read-only, and diverging branches are shown to the users and never merged (constitution P8, P15; ADR 0007).

## Requirements

### Requirement: SHR-001 Using existing data from cloud storage
Setup SHALL offer `Use existing data from cloud storage` (CFG-020): sign in as in STO-006, pick one of the account's autodo vault folders, and unlock it with a user's password, or with the recovery key and a new password for a user. The newest complete generation and its objects SHALL be downloaded and verified (STO-010) before anything is kept in `/state`. The instance SHALL get a new identifier, and the audit log SHALL record the join or restore. This is P8's restore path.

#### Scenario: SHR-001.a Restoring a lost instance with the recovery key
- **GIVEN** a fake Google Drive holding the vault folder of an instance whose database holds a known todo and whose archive holds a known document, and whose holder's heartbeat is older than the lease's time to live
- **WHEN** a user on a fresh container chooses `Use existing data from cloud storage`, connects the fake Google Drive, picks that folder, enters the recovery key and a new password for `alex`, confirms taking over the write lease, and finishes the wizard
- **THEN** `alex` SHALL be logged in with the new password, the todo and the document SHALL be there, the instance SHALL hold the write lease under a new instance identifier, the next `sync` run SHALL publish a generation whose parent is the restored one, and the audit log SHALL record a restore from cloud storage by actor `recovery`

#### Scenario: SHR-001.b Joining with your own login
- **GIVEN** a cloud folder of a vault with the users `alex` and `sam`, whose holder `alex-laptop` has a live heartbeat
- **WHEN** a user on a fresh container uses the existing data, names the machine `sam-laptop` and logs in as `sam` with `sam`'s password
- **THEN** `sam` SHALL see the same data, the instance SHALL be a reader whose sharing state says that `alex` is making changes on `alex-laptop`, the vault header SHALL be unchanged, and the audit log SHALL record that `sam-laptop` joined

#### Scenario: SHR-001.c A wrong password or unknown user writes nothing
- **WHEN** the user enters a wrong password, a user name without a slot, or a wrong recovery key
- **THEN** the wizard SHALL refuse with the same generic error, nothing SHALL be downloaded or written to `/state`, and nothing in the cloud folder SHALL change

#### Scenario: SHR-001.d A damaged generation is refused
- **GIVEN** a cloud folder whose newest generation lists an object that was altered
- **WHEN** a user unlocks it in the wizard
- **THEN** the wizard SHALL say the cloud copy does not verify and name the object, `/state` SHALL hold no vault, database or storage folder afterwards, and the wizard SHALL offer to go back

#### Scenario: SHR-001.e No vault in the account
- **GIVEN** a cloud account without any autodo vault folder
- **WHEN** a user chooses `Use existing data from cloud storage` and signs in
- **THEN** the wizard SHALL say that this account holds no autodo data and offer `Start fresh`, keeping the sign-in for the cloud storage step

#### Scenario: SHR-001.f A recovery-key restore needs the lease
- **GIVEN** a cloud folder whose holder has a live heartbeat
- **WHEN** a user tries to restore it with the recovery key
- **THEN** the wizard SHALL refuse, saying a new password can only be set while no other computer is making changes, name the holder's user and machine, and write nothing

### Requirement: SHR-002 Taking the write lease
An instance with cloud storage SHALL take the lease by storing a `claiming` state, waiting the settle window and reading the other instances' lease states again. If another instance holds it with a live heartbeat, or has an earlier live claim (the lower instance identifier breaking a tie), it SHALL withdraw and be a reader; otherwise it SHALL store `held`. A holder that restarts SHALL hold again without a claim if no one claimed since and the newest generation is its own.

#### Scenario: SHR-002.a A lone instance takes the lease
- **GIVEN** a cloud folder with no other instance
- **WHEN** an instance claims the lease
- **THEN** it SHALL be `claiming` and read-only during the settle window, and after it SHALL hold the lease and allow changes

#### Scenario: SHR-002.b Two claims at once
- **GIVEN** two instances that claim the lease within the same settle window
- **WHEN** both settle windows have passed
- **THEN** only the instance with the earlier claim SHALL hold the lease, and the other SHALL be a reader naming the holder

#### Scenario: SHR-002.c The holder starts again
- **GIVEN** an instance that held the lease and was restarted within the time to live
- **WHEN** a user logs in
- **THEN** it SHALL hold the lease without a settle window, and no claim SHALL be stored

### Requirement: SHR-003 Heartbeat and release
While it holds the lease, an instance SHALL refresh its heartbeat in its own lease state every minute while another instance has a live heartbeat (else SHR-016). A user SHALL be able to release the lease; releasing, and stopping the instance, SHALL first publish a generation if the data changed, and then store `released`.

#### Scenario: SHR-003.a Heartbeat
- **GIVEN** an instance holding the lease, and another instance with a live heartbeat
- **WHEN** three minutes pass
- **THEN** its lease state in the cloud folder SHALL show a heartbeat less than a minute and a half old

#### Scenario: SHR-003.b Releasing publishes first
- **GIVEN** a holder with a change that is not in any generation
- **WHEN** a user releases the lease
- **THEN** a generation holding the change SHALL be complete before the lease state shows `released`, the instance SHALL be a reader afterwards, and the audit log SHALL record the release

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

### Requirement: SHR-005 Handover request
A reader SHALL be able to request the lease. The holder's sharing state SHALL then say who asks from which machine. Handing over SHALL release as in SHR-003, after which the requesting instance SHALL claim the lease as in SHR-002. A request SHALL lapse after one hour or when its instance withdraws it.

#### Scenario: SHR-005.a Handing over
- **GIVEN** a holder `alex-laptop` and a reader `sam-laptop`
- **WHEN** `sam-laptop` requests the lease and `alex-laptop` hands it over
- **THEN** `sam-laptop` SHALL hold the lease, `alex-laptop` SHALL be a reader whose sharing state names `sam`, every change made on `alex-laptop` before the handover SHALL be on `sam-laptop`, and the audit log SHALL record the request and the handover

#### Scenario: SHR-005.b An unanswered request lapses
- **WHEN** a request is not answered within one hour
- **THEN** the holder's sharing state SHALL no longer name it, and the reader's SHALL say the request lapsed

### Requirement: SHR-006 Taking over a stale lease
When the holder's heartbeat is older than the time to live, a reader SHALL offer `Take over`. Taking over SHALL need a confirmation that says changes made on the holder since its last generation may end up on a separate branch (SHR-008), and SHALL then claim the lease as in SHR-002.

#### Scenario: SHR-006.a Taking over after the holder vanished
- **GIVEN** a reader whose holder's heartbeat is older than the time to live
- **WHEN** a user chooses `Take over` without confirming, and then confirms
- **THEN** the first attempt SHALL change nothing, and after the second the reader SHALL hold the lease, and the audit log SHALL record the takeover naming the previous holder

#### Scenario: SHR-006.b A live lease cannot be taken over
- **GIVEN** a reader whose holder's heartbeat is within the time to live
- **WHEN** a client posts a takeover
- **THEN** it SHALL be refused and nothing SHALL be stored

### Requirement: SHR-007 Importing before changing
Before allowing changes, a new holder SHALL import the newest generation that descends from its own data, with its objects. Each generation's manifest SHALL record, per instance, the newest generation of that instance it descends from, so that descent can be decided after older generations were removed.

#### Scenario: SHR-007.a Taking the lease brings the newest data
- **GIVEN** a reader `sam-laptop` whose local copy is one generation behind the holder's newest
- **WHEN** the holder releases and `sam-laptop` takes the lease
- **THEN** `sam-laptop` SHALL allow changes only after its database and local store match the holder's newest generation

#### Scenario: SHR-007.b Descent survives retention
- **GIVEN** generations published alternately by two instances, with only the newest of each kept in the cloud folder
- **WHEN** either instance decides whether the other's newest generation descends from its own
- **THEN** it SHALL decide correctly from the manifests alone

### Requirement: SHR-008 Forks are shown and resolved by a user
When two newest generations exist and neither descends from the other, every instance that sees them SHALL refuse changes and report the two branches with their instance, user, machine, time and row count per table. When one is picked, the instance SHALL take the lease, import it and publish a generation descending from both. The other branch SHALL be kept as a set-aside copy until it is deleted on request. Nothing SHALL be merged.

#### Scenario: SHR-008.a A stale holder that kept working
- **GIVEN** `sam-laptop` took over from `alex-laptop` and published a generation, while `alex-laptop`, offline, kept its claim and made a change
- **WHEN** `alex-laptop` comes back online
- **THEN** both instances SHALL refuse changes, and both SHALL report the two branches with their row counts

#### Scenario: SHR-008.b Picking a branch
- **GIVEN** the fork of SHR-008.a
- **WHEN** `sam-laptop`'s branch is picked on `sam-laptop`
- **THEN** `sam-laptop` SHALL hold the lease, its next generation SHALL descend from both branches, both instances SHALL stop reporting the fork, `alex-laptop`'s branch SHALL be listed as set aside, and the audit log SHALL record the choice

#### Scenario: SHR-008.c A set-aside branch is deleted only on request
- **GIVEN** a set-aside branch
- **WHEN** the `sync` job runs several times, and later the branch is deleted on request
- **THEN** the branch and every object only it lists SHALL stay until the deletion, and then be removed, and the audit log SHALL record the deletion

### Requirement: SHR-009 Each instance writes only its own files
In the cloud folder an instance SHALL write only under its own `instances/<instance id>/`, objects under `objects/`, and, while it holds the lease, the vault header. Its lease state and handover request SHALL be encrypted by the vault like its `instance.json`. The settle window SHALL be 30 seconds, the heartbeat interval one minute, and the time to live ten minutes.

#### Scenario: SHR-009.a Writes stay in their own place
- **GIVEN** a recording driver shared by a holder and a reader
- **WHEN** the holder syncs, adds a user and hands over, and the reader requests the lease, claims it and syncs
- **THEN** every put and delete SHALL be under the writer's own instance folder or `objects/`, or the vault header written while holding the lease, and no lease state or request SHALL contain a user or machine name in plain text

### Requirement: SHR-010 Tied connections on another instance
A connection tied to one instance (CON-004, mail connections) SHALL be used only by the jobs of that instance, and only while it holds the lease. On every other instance it SHALL be `not reachable here`, and the holder SHALL be able to remove it.

#### Scenario: SHR-010.a Removing another instance's tied connection
- **GIVEN** a holder `sam-laptop` whose data holds a mail connection tied to `alex-laptop`
- **WHEN** a user removes that connection in Connections
- **THEN** the connection SHALL be removed and keep its imported mail, and the audit log SHALL record the removal

#### Scenario: SHR-010.b A tied connection waits for its own instance to hold the lease
- **GIVEN** `alex-laptop` is a reader and holds the only tied mail connection
- **WHEN** `mail-sweep` is due on `alex-laptop`, and on the holder `sam-laptop`
- **THEN** neither instance SHALL sweep that connection, and once `alex-laptop` holds the lease its next due run SHALL sweep it

### Requirement: SHR-011 Replacing this computer's data with a vault from cloud storage
An instance SHALL be able to replace its data with another vault folder of the connected account, unlocked as in SHR-001. The instance SHALL then use that vault as if it had joined it, keeping only its own settings in `/state`. Local changes that are in no cloud copy SHALL need an explicit acknowledgement. The old cloud folder SHALL be left untouched, and the old data SHALL not change until the new data is verified.

#### Scenario: SHR-011.a Switching to another vault
- **GIVEN** an instance `alex-laptop` syncing its own vault to a fake Google Drive account that also holds the folder of another vault with the user `sam`
- **WHEN** a user picks that other folder, unlocks it as `sam` and confirms the replacement
- **THEN** `alex-laptop` SHALL hold the other vault's data after `sam` logs in, keep its LAN access and host names, follow the lease of the other vault, and leave the old vault's cloud folder unchanged, and the other vault's holder SHALL record in its audit log that `alex-laptop` joined

#### Scenario: SHR-011.b Data that no cloud copy holds
- **GIVEN** an instance with a change that is in no generation in the cloud folder
- **WHEN** its data is replaced without the acknowledgement, and then with it
- **THEN** the first attempt SHALL be refused naming the missing acknowledgement and change nothing, and the second SHALL replace the data

#### Scenario: SHR-011.c A failed replacement keeps the old data
- **GIVEN** the chosen vault's newest generation lists an object that was altered
- **WHEN** it is unlocked and the replacement confirmed
- **THEN** the replacement SHALL be refused naming the object that does not verify, the instance SHALL keep its own vault, database, local store and cloud sign-in, and the user SHALL stay logged in

#### Scenario: SHR-011.d Only another vault can be picked
- **WHEN** the vaults to replace with are listed on an instance whose account holds only this instance's own vault folder
- **THEN** the list SHALL be empty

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

### Requirement: SHR-015 Reading the folder's lease state quickly
Each step of the lease loop SHALL read every instance's lease state, and the manifest of only each instance's newest complete generation and of each set-aside branch. A manifest, once read, SHALL be kept on the instance, sealed by the vault, and SHALL NOT be fetched again, also after the instance restarts. A kept manifest that is no longer in the cloud folder SHALL be dropped, and disconnecting cloud storage or replacing the data SHALL remove the kept manifests.

#### Scenario: SHR-015.a A restart fetches no manifest read before
- **GIVEN** a reader `sam-laptop` that has completed a lease step, and the holder `alex-laptop` that has since published a new generation
- **WHEN** `sam-laptop` restarts and takes its first lease step
- **THEN** it SHALL fetch the lease states and only the holder's new manifest, it SHALL show the same holder and newest generation as before, and the holder's previous manifest SHALL no longer be kept

#### Scenario: SHR-015.b Older generations are not read
- **GIVEN** a cloud folder that still holds an older complete generation of `alex-laptop` beside its newest, whose manifest cannot be read
- **WHEN** `sam-laptop` takes a lease step
- **THEN** it SHALL not fetch the older generation's manifest, and the step SHALL succeed

### Requirement: SHR-016 Alone on the cloud folder
While no other instance has a live heartbeat, the holder SHALL look at the cloud folder and refresh its heartbeat every five minutes, half of the time to live. After a failed attempt it SHALL try again within a minute.

#### Scenario: SHR-016.a Alone, the cloud folder is left in peace
- **GIVEN** an instance holding the lease, and no other instance with a live heartbeat
- **WHEN** an hour passes
- **THEN** it SHALL have looked at the cloud folder at most 13 times, and its heartbeat SHALL never have been older than six minutes

#### Scenario: SHR-016.b Another computer comes back
- **GIVEN** the instance of SHR-016.a
- **WHEN** another instance starts and stores its lease state
- **THEN** within six minutes the holder SHALL know of it, and from then on SHALL refresh its heartbeat every minute
