# ingestion/ingestion-core Specification

## Purpose

Turns files dropped by the user into ledger records exactly once, keeping an immutable copy of every input and a full audit trail from each record back to the file it came from.

## Requirements

### Requirement: ING-009 Encrypted raw object store
Raw inputs SHALL be kept in the storage backend as immutable objects addressed by the sha256 of their content. Each object SHALL be encrypted (VLT-003) and stored under a name derived with HMAC from that sha256, so the name reveals neither the content nor its hash. Storing content that is already present SHALL leave the existing object untouched. Reading SHALL decrypt the object and re-check its sha256.

#### Scenario: ING-009.a Store and read back
- **WHEN** some bytes are stored and then read back by their sha256
- **THEN** the read SHALL return exactly the stored bytes

#### Scenario: ING-009.b Identical content is stored once
- **GIVEN** some bytes have been stored
- **WHEN** the same bytes are stored again
- **THEN** the same sha256 SHALL be returned, no object SHALL be written, and the backend SHALL hold one object for that content

#### Scenario: ING-009.c Names reveal nothing
- **WHEN** the same bytes are stored in two vaults
- **THEN** neither object's name SHALL contain the content's sha256, and the two names SHALL differ

#### Scenario: ING-009.d Integrity is checked on every read
- **WHEN** a stored object is altered, replaced by another object's ciphertext, or missing
- **THEN** the read SHALL fail with an integrity error naming the sha256, and no content SHALL be returned
