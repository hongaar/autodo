## MODIFIED Requirements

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
