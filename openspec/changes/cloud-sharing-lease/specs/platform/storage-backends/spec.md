## MODIFIED Requirements

### Requirement: STO-003 Permanent lease holder on a local backend
An instance without cloud storage connected SHALL be the permanent holder of its own write lease: it SHALL never wait for or hand over the lease, and the health and settings pages SHALL say `this instance holds the write lease (single instance)`. An instance with cloud storage connected SHALL hold the lease only as in SHR-002, and the health and `Cloud storage` pages SHALL say whether it holds the lease, is claiming it, or is a reader, naming the holder.

#### Scenario: STO-003.a Lease is always held
- **GIVEN** an instance without cloud storage connected
- **WHEN** a job is due, or a user opens the settings page
- **THEN** the job SHALL start without any lease check that could refuse it, and the page SHALL show the single-instance lease text

#### Scenario: STO-003.b Lease state with cloud storage
- **GIVEN** a holder `alex-laptop` and a reader `sam-laptop` sharing a cloud folder
- **WHEN** a user opens the health page and the `Cloud storage` page on each
- **THEN** `alex-laptop` SHALL say it holds the write lease, and `sam-laptop` SHALL say it is read-only while `alex` makes changes on `alex-laptop`, with the holder's last heartbeat

### Requirement: STO-007 What is kept in cloud storage
The cloud folder SHALL hold the vault header, the encrypted objects, and per instance its encrypted `instance.json`, its encrypted lease state, and its database generations with their manifests, and any set-aside branch it keeps (SHR-008). Everything except the vault header SHALL be encrypted by the vault. The `inbox/` prefix SHALL be reserved and left untouched.

#### Scenario: STO-007.a Folder layout
- **GIVEN** an instance with two objects that has completed a `sync` run
- **WHEN** the cloud folder is listed
- **THEN** it SHALL hold exactly `vault.json`, the two objects under `objects/`, and under `instances/<instance id>/` the file `instance.json`, the lease state and one generation's database copy and manifest, and an object a test put under `inbox/` SHALL be unchanged

#### Scenario: STO-007.b Everything but the header is ciphertext
- **GIVEN** an instance whose database and objects contain a known marker text and whose instance name is `alex-laptop`
- **WHEN** every file in the cloud folder is read as bytes after a `sync` run
- **THEN** neither the marker nor `alex-laptop` SHALL appear in any of them, and `vault.json` SHALL hold only wrapped keys as in VLT-001

#### Scenario: STO-007.c The header copy follows the vault
- **GIVEN** cloud storage is connected
- **WHEN** a user is added, and later the recovery key is replaced
- **THEN** within one minute of each change the cloud `vault.json` SHALL equal the live vault header

### Requirement: STO-008 The sync job
While cloud storage is connected and the instance holds the lease, the `sync` job SHALL upload every local object the cloud folder lacks and then, if the database changed since the last generation, publish a new generation. A generation SHALL count only once its manifest is stored, and its manifest SHALL be stored only after its database copy and every object it lists. On a reader, the `sync` job SHALL instead import the newest complete generation if it is newer than the one shown (SHR-004).

#### Scenario: STO-008.a Changes reach the cloud
- **GIVEN** a synced instance
- **WHEN** a user stores a document and the `sync` job runs
- **THEN** the document's object and a new generation listing it SHALL be in the cloud folder, and the run SHALL be recorded as `succeeded` naming the generation

#### Scenario: STO-008.b Nothing changed
- **GIVEN** a synced instance whose database and objects did not change since the last generation
- **WHEN** the `sync` job runs
- **THEN** it SHALL record a `succeeded` run saying everything is up to date, and no new generation SHALL be published

#### Scenario: STO-008.c An interrupted sync leaves no partial generation
- **GIVEN** a driver that fails after the database copy was uploaded
- **WHEN** the `sync` job runs, and later runs again with a working driver
- **THEN** the first run SHALL be recorded as `failed` with the driver's error, no reader SHALL see the partial generation as complete, and the second run SHALL publish a complete generation

#### Scenario: STO-008.d A reader imports instead of publishing
- **GIVEN** a reader whose holder published a newer generation
- **WHEN** the `sync` job runs on the reader
- **THEN** it SHALL record a `succeeded` run naming the imported generation, and nothing under the reader's instance folder except its lease state SHALL change

### Requirement: STO-009 Only the newest generation is kept
Once a new generation is complete, the instance SHALL delete its own older generations from the cloud folder, and then every object that the local store no longer holds and that no instance's newest generation nor any set-aside branch lists. Older points in time are left to the cloud provider's own version history.

#### Scenario: STO-009.a Older generations are removed after a complete one
- **GIVEN** a cloud folder with this instance's generations 1 and 2, and an object listed only by generation 1 that the local store no longer holds
- **WHEN** generation 3 is published, and in another run a driver fails after generation 4's database copy was uploaded
- **THEN** after the first run only generation 3 and the objects it lists SHALL remain, and after the failed run generation 3 SHALL still be in the cloud folder, complete

#### Scenario: STO-009.b Another instance's objects are kept
- **GIVEN** a cloud folder where another instance's newest generation, or a set-aside branch, lists an object that this instance's newest generation does not list and its local store does not hold
- **WHEN** this instance publishes a generation
- **THEN** the object SHALL remain, and no file under another instance's folder SHALL be deleted

### Requirement: STO-012 Staleness warnings
Home SHALL show a prominent warning when cloud storage is connected but no `sync` run succeeded in the last 48 hours, and when the latest drill failed or no drill succeeded in the last 35 days, each linking to the `Cloud storage` page. On a reader, the sync warning SHALL instead be about the newest generation in the cloud folder being older than 48 hours, naming its holder. The health indicator SHALL count these; other pages SHALL NOT repeat them.

#### Scenario: STO-012.a Sync too old or missing
- **WHEN** cloud storage is connected and the last successful `sync` run is more than 48 hours old, or there has never been one
- **THEN** Home SHALL show a warning with the time of the last successful sync, or saying there is none, linking to the `Cloud storage` page, the health indicator on every page SHALL count it, and other pages SHALL NOT show the warning

#### Scenario: STO-012.b Drill failed or overdue
- **WHEN** the latest drill failed, or no drill succeeded in the last 35 days
- **THEN** Home SHALL show a warning saying so, linking to the `Cloud storage` page, and the health indicator on every page SHALL count it

#### Scenario: STO-012.c The holder stopped publishing
- **GIVEN** a reader whose own `sync` runs succeed, while the newest generation in the cloud folder is more than 48 hours old
- **WHEN** a user opens Home on the reader
- **THEN** Home SHALL warn that the newest data from `alex-laptop` is more than 48 hours old, naming the holder, and SHALL link to the `Cloud storage` page
