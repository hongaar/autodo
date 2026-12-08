# platform/shared-data Specification

## Purpose

Lets several instances use one vault through the same cloud storage folder safely: setup can use existing data from cloud storage to join or restore, one instance at a time holds the write lease while the others show the newest data read-only, and diverging branches are shown to the users and never merged (constitution P8, P15; ADR 0007).

## Requirements

### Requirement: SHR-001 Using existing data from cloud storage
Setup SHALL offer `Use existing data from cloud storage` (CFG-001): sign in as in STO-006, pick one of the account's autodo vault folders, and unlock it with a user's password, or with the recovery key and a new password for a user. The newest complete generation and its objects SHALL be downloaded and verified (STO-010) before anything is kept in `/state`. The instance SHALL get a new identifier, and the audit log SHALL record the join or restore. This is P8's restore path.

#### Scenario: SHR-001.a Restoring a lost instance with the recovery key
- **GIVEN** a fake Google Drive holding the vault folder of an instance whose database holds a known todo and whose archive holds a known document, and whose holder's heartbeat is older than the lease's time to live
- **WHEN** a user on a fresh container chooses `Use existing data from cloud storage`, connects the fake Google Drive, picks that folder, enters the recovery key and a new password for `alex`, confirms taking over the write lease, and finishes the wizard
- **THEN** `alex` SHALL be logged in with the new password, the todo and the document SHALL be shown, the instance SHALL hold the write lease under a new instance identifier, the next `sync` run SHALL publish a generation whose parent is the restored one, and the audit log SHALL record a restore from cloud storage by actor `recovery`

#### Scenario: SHR-001.b Joining with your own login
- **GIVEN** a cloud folder of a vault with the users `alex` and `sam`, whose holder `alex-laptop` has a live heartbeat
- **WHEN** a user on a fresh container uses the existing data, names the machine `sam-laptop` and logs in as `sam` with `sam`'s password
- **THEN** `sam` SHALL see the same data, the instance SHALL be a reader showing that `alex` is making changes on `alex-laptop`, the vault header SHALL be unchanged, and the audit log SHALL record that `sam-laptop` joined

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
While it holds the lease, an instance SHALL refresh its heartbeat in its own lease state every minute. A user SHALL be able to release the lease from the `Cloud storage` page; releasing, and stopping the instance, SHALL first publish a generation if the data changed, and then store `released`.

#### Scenario: SHR-003.a Heartbeat
- **GIVEN** an instance holding the lease
- **WHEN** three minutes pass
- **THEN** its lease state in the cloud folder SHALL show a heartbeat less than a minute and a half old

#### Scenario: SHR-003.b Releasing publishes first
- **GIVEN** a holder with a change that is not in any generation
- **WHEN** a user releases the lease
- **THEN** a generation holding the change SHALL be complete before the lease state shows `released`, the instance SHALL be a reader afterwards, and the audit log SHALL record the release

### Requirement: SHR-004 Read-only view on a reader
An instance without the lease SHALL show the newest complete generation, importing a newer one within five minutes. It SHALL refuse every change to shared data with a message naming the holder, and show on every page `Read-only: <user> is making changes on <machine> since <time>, last seen <time>`. Logging in and out and the lease and fork actions SHALL stay possible. No job but the import SHALL run on a reader.

#### Scenario: SHR-004.a A reader follows the holder
- **GIVEN** a holder `alex-laptop` and a reader `sam-laptop`
- **WHEN** `alex` adds a todo on the holder and the holder publishes a generation
- **THEN** within five minutes the todo SHALL be shown on the reader, and the reader's banner SHALL name `alex` and `alex-laptop`

#### Scenario: SHR-004.b Changes are refused on a reader
- **GIVEN** a reader
- **WHEN** a user adds a todo, edits a scope, adds a user, replaces the recovery key or uses the recovery page, and the `mail-sweep` job is due
- **THEN** each change SHALL be refused with a message naming the holder, the database and the local store SHALL be unchanged, and no `mail-sweep` run SHALL start

### Requirement: SHR-005 Handover request
A user on a reader SHALL be able to request the lease. The holder SHALL then show, on every page, who asks from which machine, with `Hand over`. Handing over SHALL release as in SHR-003, after which the requesting instance SHALL claim the lease as in SHR-002. A request SHALL lapse after one hour or when its instance withdraws it.

#### Scenario: SHR-005.a Handing over
- **GIVEN** a holder `alex-laptop` and a reader `sam-laptop`
- **WHEN** `sam` requests the lease and `alex` chooses `Hand over`
- **THEN** `sam-laptop` SHALL hold the lease, `alex-laptop` SHALL be a reader showing `sam`, every change made on `alex-laptop` before the handover SHALL be on `sam-laptop`, and the audit log SHALL record the request and the handover

#### Scenario: SHR-005.b An unanswered request lapses
- **WHEN** a request is not answered within one hour
- **THEN** the holder SHALL no longer show it, and the reader SHALL say the request lapsed and offer to ask again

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
When two newest generations exist and neither descends from the other, every instance that sees them SHALL refuse changes and show the two branches with their instance, user, machine, time and row count per table. A user SHALL pick one; the instance SHALL take the lease, import it and publish a generation descending from both. The other branch SHALL be kept as a set-aside copy until a user deletes it after confirmation. Nothing SHALL be merged.

#### Scenario: SHR-008.a A stale holder that kept working
- **GIVEN** `sam-laptop` took over from `alex-laptop` and published a generation, while `alex-laptop`, offline, kept its claim and made a change
- **WHEN** `alex-laptop` comes back online
- **THEN** both instances SHALL refuse changes, and both SHALL show the two branches with their row counts

#### Scenario: SHR-008.b Picking a branch
- **GIVEN** the fork of SHR-008.a
- **WHEN** a user on `sam-laptop` picks `sam-laptop`'s branch and confirms
- **THEN** `sam-laptop` SHALL hold the lease, its next generation SHALL descend from both branches, both instances SHALL stop showing the fork, `alex-laptop`'s branch SHALL be listed as set aside, and the audit log SHALL record the choice

#### Scenario: SHR-008.c A set-aside branch is deleted only on request
- **GIVEN** a set-aside branch
- **WHEN** the `sync` job runs several times, and later a user deletes the branch without confirming and then confirms
- **THEN** the branch and every object only it lists SHALL stay until the confirmed deletion, and then be removed, and the audit log SHALL record the deletion

### Requirement: SHR-009 Each instance writes only its own files
In the cloud folder an instance SHALL write only under its own `instances/<instance id>/`, objects under `objects/`, and, while it holds the lease, the vault header. Its lease state and handover request SHALL be encrypted by the vault like its `instance.json`. The settle window SHALL be 30 seconds, the heartbeat interval one minute, and the time to live ten minutes.

#### Scenario: SHR-009.a Writes stay in their own place
- **GIVEN** a recording driver shared by a holder and a reader
- **WHEN** the holder syncs, adds a user and hands over, and the reader requests the lease, claims it and syncs
- **THEN** every put and delete SHALL be under the writer's own instance folder or `objects/`, or the vault header written while holding the lease, and no lease state or request SHALL contain a user or machine name in plain text

### Requirement: SHR-010 Tied connections on another instance
A connection tied to one instance (CON-004, mail connections) SHALL be used only by the jobs of that instance, and only while it holds the lease. On every other instance it SHALL be shown as `not reachable here`, and the holder SHALL be able to remove it after a confirmation that names the instance it is tied to.

#### Scenario: SHR-010.a Removing another instance's tied connection
- **GIVEN** a holder `sam-laptop` whose data holds a mail connection tied to `alex-laptop`
- **WHEN** a user removes that connection without confirming, and then confirms
- **THEN** the first attempt SHALL change nothing, the second SHALL remove the connection and keep its imported mail, and the audit log SHALL record the removal

#### Scenario: SHR-010.b A tied connection waits for its own instance to hold the lease
- **GIVEN** `alex-laptop` is a reader and holds the only tied mail connection
- **WHEN** `mail-sweep` is due on `alex-laptop`, and on the holder `sam-laptop`
- **THEN** neither instance SHALL sweep that connection, and once `alex-laptop` holds the lease its next due run SHALL sweep it

### Requirement: SHR-011 Replacing this computer's data with a vault from cloud storage
The `Cloud storage` page SHALL offer `Replace this computer's data with a vault from cloud storage`: pick another vault folder of the connected account, unlock it as in SHR-001 and confirm. The instance SHALL then use that vault as if it had joined it, keeping only its own settings in `/state`. The confirmation SHALL say whether local changes are in no cloud copy. The old cloud folder SHALL be left untouched, and the old data SHALL not change until the new data is verified.

#### Scenario: SHR-011.a Switching to another vault
- **GIVEN** an instance `alex-laptop` syncing its own vault to a fake Google Drive account that also holds the folder of another vault with the user `sam`
- **WHEN** a user picks that other folder, unlocks it as `sam` and confirms the replacement
- **THEN** `alex-laptop` SHALL show the other vault's data after `sam` logs in, keep its LAN access and host names, follow the lease of the other vault, and leave the old vault's cloud folder unchanged, and the other vault's holder SHALL record in its audit log that `alex-laptop` joined

#### Scenario: SHR-011.b Data that no cloud copy holds
- **GIVEN** an instance with a change that is in no generation in the cloud folder
- **WHEN** a user asks to replace its data without ticking `I understand this computer's changes since <time> are lost`, and then with it ticked
- **THEN** the first attempt SHALL be refused naming the missing acknowledgement and change nothing, and the second SHALL replace the data

#### Scenario: SHR-011.c A failed replacement keeps the old data
- **GIVEN** the chosen vault's newest generation lists an object that was altered
- **WHEN** a user unlocks it and confirms the replacement
- **THEN** the page SHALL say the cloud copy does not verify and name the object, the instance SHALL keep its own vault, database, local store and cloud sign-in, and the user SHALL stay logged in

#### Scenario: SHR-011.d Only another vault can be picked
- **WHEN** a user opens the replacement on an instance whose account holds only this instance's own vault folder
- **THEN** the page SHALL say there is no other vault in this account, and offer nothing to pick
