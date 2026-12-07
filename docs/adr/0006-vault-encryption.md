# ADR 0006: App vault and encryption at rest

- Status: accepted (owner approval 2026-11-30, change `constitution-self-contained`)
- Date: 2026-11-30

## Context
Today secrets live in `pass` (GPG) on the host, and encryption at rest relies on BitLocker covering the WSL disk.
`autodo doctor` warns until BitLocker is confirmed on. Neither works for a container (ADR 0005), and neither
protects a data location that a sync client copies to a second laptop (ADR 0007). The owner chose an app-level
vault that the web login unlocks.

## Options
1. Keep `pass`, mounting the GPG agent socket into the container.
2. A vault with its own passphrase, entered on an "Unlock" page after each restart.
3. **A vault whose data key is wrapped once per user password and once by a recovery key, so logging in unlocks
   it.**

## Decision
Option 3.
- **Keys:**
  - **Data key:** 256 random bits, generated once.
  - **Purpose keys** are derived from the data key with HKDF-SHA256:
    - `db` for SQLCipher
    - `objects` for AES-256-GCM file encryption
    - `names` for HMAC-SHA256 object names
    - `restic` for the backup repository password
- **Key slots:**
  - The vault header (`vault.json`) holds one slot per user, plus a recovery slot.
  - In each slot, the data key is wrapped with AES-256-GCM under a key derived by argon2id from that user's
    password, or from the recovery key, with a per-slot salt and stored parameters.
  - The slot ID and vault ID are the associated data, so slots can't be swapped.
- **Login unlocks:**
  - Logging in means unwrapping your own slot. That one step authenticates you and unlocks the vault. Password
    hashes no longer live in the database, because the database can't be opened before the vault is unlocked.
  - The data key stays in memory only. After a restart the instance is locked until someone logs in.
  - Jobs that run while the vault is locked record `locked; log in to unlock`, the same behaviour as SEC-002
    today.
  - Login lockout counters live in `/state`, outside the vault.
- **Recovery key:** 256 random bits, shown once in groups of words or characters to print. It goes on the
  recovery sheet (ADR 0003) and replaces the GPG key export there.
- **What is encrypted:**
  - The database, with SQLCipher (`db` key).
  - Raw files, documents and mail, each as an AES-256-GCM object with a random nonce, named by the HMAC of the
    plaintext SHA-256. This keeps deduplication (P4) without exposing content hashes.
  - Secrets (restic password, API tokens) in a vault table inside the encrypted database.

  The vault header itself holds only wrapped keys.
- **Secret handling rules are kept (SEC-001.c):** no secret value in argv, the environment, logs or the
  repository. restic gets its password on stdin.
- **Migration:** a one-time import in the first-run wizard reads the existing data dir and the `pass` entries
  (run once on the host, or through a temporary mount). It writes them into the vault, and the `pass` adapter is
  then retired. The `SecretStore` port stays (P6).
- **Libraries:** `cryptography` (AES-GCM, HKDF, HMAC), `argon2-cffi` (already used), and SQLCipher through
  `sqlcipher3`. A cp313 manylinux wheel exists, so no builder stage is needed (checked
  2026-12-02).

## Consequences
- SQLCipher becomes part of the stack now, instead of the optional Phase 7 ADR.
- Losing every user password **and** the recovery key loses the data. This is the same exposure as losing the
  restic password today.
- Removing a user deletes their slot, but they may already have the data key. Whether to offer a data-key
  rotation (re-encrypting everything) is up to the `vault` spec.
- BitLocker or LUKS on the host stays recommended in the health page, but it no longer blocks anything.

## Amendment (2026-12-02, change `platform-reset`)
- **No migration.** The one-time import of the old data dir and the `pass` entries is dropped. Step 1 removes
  everything it would carry over: the ledger, the CLI users and the `pass` secret store. The old host data dir,
  its `pass` entry and its restic repository stay untouched as an archive until step 7 re-imports the bank
  files.
- **User names in the header.** Each user slot carries its user name in plain text, so a login finds its slot
  directly. An unknown name costs one argon2id run too, so it fails in about the same time. User names are not
  secret (the audit log shows them). Step 8 looks at this again when a shared backend makes the header visible
  to more machines.
- **Header layout.** The header is `vault/header.json` in the storage backend. A copy, `vault-header.json`, sits
  next to the backup repository, so the recovery key alone can restore (BAK-008, BAK-009).
- **The `SecretStore` port** is removed with the `pass` adapter, because nothing stores a secret yet. The only
  secret in step 1, restic's password, is derived from the data key. Step 2 brings a vault table for secrets
  with the first API key.

## Amendment (2026-12-07, change `storage-drivers-sync`)
- **Purpose keys:** `restic` is no longer derived; a `cloud` purpose key seals the cloud storage driver's
  credentials in `/state/cloud/credentials.enc` (VLT-007.a, ADR 0017).
- **Header copy:** the cloud folder's `vault.json` replaces the copy next to the backups (STO-007.c).
- **Helper programs:** a program that only reads a secret from a file gets it in a memory-backed folder readable by
  the app user only, removed after the call (the Proton Drive CLI session, VLT-004.a).
