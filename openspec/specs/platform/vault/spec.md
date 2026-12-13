# platform/vault Specification

## Purpose

Keeps everything autodo stores at rest encrypted under one data key that each user's login, or the printed recovery key, unlocks, so the data stays readable to its users and to no one else (constitution P14, ADR 0006).

## Requirements

### Requirement: VLT-001 One data key, wrapped per user and by the recovery key
When the vault is created it SHALL generate a random 256-bit data key and a 256-bit recovery key. The vault header SHALL hold one key slot per user and one recovery slot, and one slot per passkey (USR-010), each wrapping the data key under a key derived from that password or recovery key with argon2id, or from that passkey's PRF output with HKDF-SHA256. Each slot SHALL be bound to its vault and slot identifier. The header SHALL contain no plaintext key, password, password hash or PRF output.

#### Scenario: VLT-001.a The header holds only wrapped keys
- **GIVEN** a vault created with the user `alex` and a known password
- **WHEN** the vault header is read
- **THEN** it SHALL contain a vault identifier, one slot for `alex` and one recovery slot, each with its salt and argon2id parameters, and neither the data key, the recovery key, the password nor any hash of the password SHALL appear in it

#### Scenario: VLT-001.b Each slot unwraps the same data key
- **WHEN** the vault is unlocked once with `alex`'s password and once with the recovery key
- **THEN** both SHALL yield the same data key

#### Scenario: VLT-001.c Slots cannot be moved
- **WHEN** a slot is copied into another vault's header, or given another slot's identifier
- **THEN** unlocking with it SHALL fail even with the right password

#### Scenario: VLT-001.d A passkey slot holds no secret
- **GIVEN** `alex` has added a passkey
- **WHEN** the vault header is read
- **THEN** its passkey slot SHALL hold the credential id, the public key, the host name, the PRF salt and the
  wrapped data key, and neither the PRF output nor any key derived from it SHALL appear in it

### Requirement: VLT-002 Logging in unlocks the vault
Unlocking SHALL take a user name and password, or a checked passkey login (USR-004) with its PRF output, unwrap that user's or that passkey's slot, and hold the data key in memory only. A wrong password, an unknown user name, or a passkey that does not unwrap its slot SHALL leave the vault as it was. The instance SHALL start locked after every restart.

#### Scenario: VLT-002.a Correct password unlocks
- **GIVEN** a locked instance with the user `alex`
- **WHEN** `alex` logs in with the correct password
- **THEN** the vault SHALL be unlocked and the database SHALL open

#### Scenario: VLT-002.b Wrong password or unknown user
- **WHEN** a login uses a wrong password, or a user name that has no slot
- **THEN** the vault SHALL stay locked and nothing SHALL be written to the vault header or the database

#### Scenario: VLT-002.c Locked after a restart
- **GIVEN** an unlocked instance
- **WHEN** the instance restarts
- **THEN** it SHALL be locked, and no file in `/state` or the storage backend SHALL contain the data key or a key derived from it

#### Scenario: VLT-002.d A passkey unlocks
- **GIVEN** a locked instance, and `alex` has added a passkey
- **WHEN** `alex` logs in with that passkey
- **THEN** the vault SHALL be unlocked with the same data key a password gives, and the database SHALL open

### Requirement: VLT-003 Data at rest is encrypted
The database SHALL be encrypted with a key derived from the data key for that purpose, and every object written to the storage backend SHALL be encrypted with AES-256-GCM under another derived key, with a fresh nonce per object. Without the data key, no stored file SHALL reveal its content.

#### Scenario: VLT-003.a Database file is encrypted
- **GIVEN** an unlocked instance that stored a record containing a known marker text
- **WHEN** the database files in `/state` are read as bytes, and opened as plain SQLite
- **THEN** the marker SHALL not appear in them and plain SQLite SHALL refuse to open them

#### Scenario: VLT-003.b Objects are encrypted
- **WHEN** an object containing a known marker text is stored and the storage backend's files are read as bytes
- **THEN** the marker SHALL not appear in any of them, and storing the same content twice SHALL produce ciphertexts with different nonces

#### Scenario: VLT-003.c A tampered object is refused
- **WHEN** one byte of a stored object is changed and the object is read
- **THEN** the read SHALL fail with an integrity error naming the object, and no plaintext SHALL be returned

### Requirement: VLT-004 Key material never leaves memory
The data key, derived keys, passwords, the recovery key and cloud storage credentials SHALL never be written to disk, to a log, to a command line or to an environment variable. A program that needs such a secret SHALL get it on standard input or in a memory-backed file that is removed after use (STO-014). Any log line or error that would contain such a value SHALL show `[secret]` in its place.

#### Scenario: VLT-004.a Programs get secrets on standard input
- **WHEN** autodo starts a helper program that needs a secret, such as the Proton Drive CLI
- **THEN** no argument or environment variable of the process SHALL contain the secret; the program SHALL get it on standard input or, when it only reads it from a file, in a memory-backed folder readable by the app user only that is gone after the process exits

#### Scenario: VLT-004.b Logs and errors are redacted
- **GIVEN** the instance knows a password, the recovery key, a derived key or a cloud storage token
- **WHEN** a log message or an error shown in the UI would contain that value
- **THEN** it SHALL show `[secret]` instead

### Requirement: VLT-005 Recovery key
The recovery key SHALL be shown only when it is created, as groups of characters that are easy to copy by hand. It SHALL unlock the vault on the recovery screen reached from the login screen, after which a new password SHALL be set for an existing user. Replacing the recovery key SHALL make only the new one work.

#### Scenario: VLT-005.a Recovering access
- **GIVEN** an instance with the user `alex` whose password is forgotten
- **WHEN** someone enters the correct recovery key on the recovery screen and sets a new valid password for `alex`
- **THEN** `alex` SHALL log in with the new password, the old password SHALL no longer work, and the audit log SHALL record a recovery by actor `recovery` for `alex`

#### Scenario: VLT-005.b Wrong recovery key
- **WHEN** a wrong recovery key is entered five times within 15 minutes
- **THEN** each attempt SHALL fail with the same generic error, and after the fifth the recovery SHALL refuse every attempt with the code `locked` for 15 minutes, also across a restart

#### Scenario: VLT-005.c Replacing the recovery key
- **GIVEN** an instance with cloud storage connected
- **WHEN** its recovery key is replaced and the new recovery sheet confirmed
- **THEN** the new key SHALL unlock the vault, the old key SHALL not, the cloud `vault.json` SHALL be replaced within one minute (STO-007.c), and the audit log SHALL record the replacement

### Requirement: VLT-006 Recovery sheet
Whenever a recovery key is created, the user SHALL get a printable recovery sheet with the recovery key, the instance name, the vault identifier, the creation date and the restore steps. Its creation SHALL be confirmed only after the user re-types the last group of the key. The sheet SHALL never be stored.

#### Scenario: VLT-006.a Sheet contents
- **WHEN** a recovery key is created
- **THEN** setting up SHALL show the recovery sheet with the key in groups, the instance name, the vault identifier, the date and the steps to restore from cloud storage, and it SHALL print on one A4 page

#### Scenario: VLT-006.b Confirmation by re-typing
- **WHEN** the user enters a wrong last group, and then the right one
- **THEN** the first attempt SHALL be refused with a message to check the sheet, and the second SHALL complete the step

#### Scenario: VLT-006.c The sheet is not kept
- **WHEN** the recovery step is completed and the next `sync` run has finished
- **THEN** no file in `/state` or the cloud folder SHALL contain the recovery key, and setting up SHALL no longer show the sheet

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
