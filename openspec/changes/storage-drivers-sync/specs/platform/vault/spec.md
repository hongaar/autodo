## MODIFIED Requirements

### Requirement: VLT-004 Key material never leaves memory
The data key, derived keys, passwords, the recovery key and cloud storage credentials SHALL never be written to disk, to a log, to a command line or to an environment variable. A program that needs such a secret SHALL get it on standard input or in a memory-backed file that is removed after use (STO-015). Any log line or error that would contain such a value SHALL show `[secret]` in its place.

#### Scenario: VLT-004.a Programs get secrets on standard input
- **WHEN** autodo starts a helper program that needs a secret, such as the Proton Drive CLI
- **THEN** no argument or environment variable of the process SHALL contain the secret; the program SHALL get it on standard input or, when it only reads it from a file, in a memory-backed folder readable by the app user only that is gone after the process exits

#### Scenario: VLT-004.b Logs and errors are redacted
- **GIVEN** the instance knows a password, the recovery key, a derived key or a cloud storage token
- **WHEN** a log message or an error shown in the UI would contain that value
- **THEN** it SHALL show `[secret]` instead

### Requirement: VLT-005 Recovery key
The recovery key SHALL be shown only when it is created, as groups of characters that are easy to copy by hand. It SHALL unlock the vault on a recovery page reached from the login page, after which a new password SHALL be set for an existing user. A logged-in user SHALL be able to replace the recovery key, after which only the new one SHALL work.

#### Scenario: VLT-005.a Recovering access
- **GIVEN** an instance with the user `alex` whose password is forgotten
- **WHEN** someone enters the correct recovery key on the recovery page and sets a new valid password for `alex`
- **THEN** `alex` SHALL log in with the new password, the old password SHALL no longer work, and the audit log SHALL record a recovery by actor `recovery` for `alex`

#### Scenario: VLT-005.b Wrong recovery key
- **WHEN** a wrong recovery key is entered five times within 15 minutes
- **THEN** each attempt SHALL fail with the same generic error, and after the fifth the recovery page SHALL refuse every attempt for 15 minutes, also across a restart

#### Scenario: VLT-005.c Replacing the recovery key
- **GIVEN** a logged-in user on an instance with cloud storage connected
- **WHEN** they replace the recovery key and confirm the new recovery sheet
- **THEN** the new key SHALL unlock the vault, the old key SHALL not, the cloud `vault.json` SHALL be replaced within one minute (STO-007.c), and the audit log SHALL record the replacement

### Requirement: VLT-006 Recovery sheet
Whenever a recovery key is created, the user SHALL get a printable recovery sheet with the recovery key, the instance name, the vault identifier, the creation date and the restore steps. Its creation SHALL be confirmed only after the user re-types the last group of the key. The sheet SHALL never be stored.

#### Scenario: VLT-006.a Sheet contents
- **WHEN** a recovery key is created
- **THEN** the recovery sheet page SHALL show the key in groups, the instance name, the vault identifier, the date and the steps to restore from cloud storage, and SHALL print on one A4 page without the site navigation

#### Scenario: VLT-006.b Confirmation by re-typing
- **WHEN** the user enters a wrong last group, and then the right one
- **THEN** the first attempt SHALL be refused with a message to check the sheet, and the second SHALL complete the step

#### Scenario: VLT-006.c The sheet is not kept
- **WHEN** the recovery step is completed and the next `sync` run has finished
- **THEN** no file in `/state` or the cloud folder SHALL contain the recovery key, and the sheet page SHALL no longer be reachable

### Requirement: VLT-007 The vault format is fixed
The strings that bind a wrapped slot to its vault and slot, and the derivation of each purpose key from the data key, SHALL be fixed constants of the vault format. A vault written by any 1.x version SHALL open in every later 1.x version.

#### Scenario: VLT-007.a Purpose keys from a known data key
- **GIVEN** a fixed 32-byte data key
- **WHEN** the database, objects, names and cloud credential keys are derived from it
- **THEN** each SHALL equal its recorded known-answer value, and no restic key SHALL be derived

#### Scenario: VLT-007.b A recorded slot unwraps
- **GIVEN** a slot recorded with a fixed secret, salt, nonce and key-derivation settings for vault `v-test` and slot `user:alex`
- **WHEN** it is unwrapped with that secret
- **THEN** it SHALL return the recorded data key, and unwrapping it as another slot or vault SHALL fail as a wrong secret
