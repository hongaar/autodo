## MODIFIED Requirements

### Requirement: SHR-003 Heartbeat and release
While it holds the lease, an instance SHALL refresh its heartbeat in its own lease state every minute. A user SHALL be able to release the lease; releasing, and stopping the instance, SHALL first publish a generation if the data changed, and then store `released`.

#### Scenario: SHR-003.a Heartbeat
- **GIVEN** an instance holding the lease
- **WHEN** three minutes pass
- **THEN** its lease state in the cloud folder SHALL show a heartbeat less than a minute and a half old

#### Scenario: SHR-003.b Releasing publishes first
- **GIVEN** a holder with a change that is not in any generation
- **WHEN** a user releases the lease
- **THEN** a generation holding the change SHALL be complete before the lease state shows `released`, the instance SHALL be a reader afterwards, and the audit log SHALL record the release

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

### Requirement: SHR-004 Read-only view on a reader
An instance without the lease SHALL show the newest complete generation, importing a newer one within five minutes. It SHALL refuse every change to shared data, an API request with `423` and the code `read_only` (API-002), and its sharing state SHALL be `Read-only: <user> is making changes on <machine> since <time>, last seen <time>`. Logging in and out SHALL stay possible. No job but the import SHALL run on a reader.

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

