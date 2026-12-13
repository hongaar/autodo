# Passkey login by default (#299)

## Why
Typing a name and a password on every login is slow, and on a phone it is the main thing between a person and
Today. A passkey on the device (fingerprint, face or screen lock) is quicker and cannot be phished. Because the
passkey is discoverable, it carries the user, so nothing needs typing.

autodo starts locked after every restart (VLT-002), and logging in is what unlocks the vault. So a passkey has to
unlock the vault too, or it would only work while someone had already logged in with a password.

## What changes
- The login screen opens on **Log in with a passkey**. Name and password stay on the same screen as the backup.
- A passkey unlocks the vault: each one has its own **passkey slot** in the vault header, wrapping the data key
  under a key derived from the passkey's WebAuthn PRF output. Only PRF-capable passkeys can be added.
- A user adds passkeys at the end of setting up, once after a password login in a browser, and in Your profile,
  where they also see and remove them.
- The Back office section This computer is now **This installation** (the machine, and who can log in), and a new
  section **Your profile** holds the user's own name, picture, password and passkeys, and Log out. The picture is
  new: an optional square photo, stored encrypted like every other object.
- A passkey belongs to the host name the page was opened on (a WebAuthn rule). Host names change: a vault
  opened from a backup, a move to the household server. So nobody is ever locked out by it: opened at an address
  with no passkey for it, or by IP address, the login screen opens on name and password and says why, and
  passkeys for an address no longer used stay listed, marked, until removed.
- Every user keeps a password, which cannot be removed, and the recovery key keeps working: both always get a
  user in, on any address.

## Scenario IDs
| Requirement | Scenarios | |
|---|---|---|
| USR-004 Web login | USR-004.d, USR-004.e | added; requirement text modified |
| USR-010 Passkeys | USR-010.a to USR-010.g | new |
| USR-011 Profile | USR-011.a to USR-011.c | new |
| USR-001, USR-003, USR-009 (renamed to Changes in This installation) | none | text: This installation |
| VLT-001 One data key, wrapped per user and by the recovery key | VLT-001.d | added; requirement text modified |
| VLT-002 Logging in unlocks the vault | VLT-002.d | added; requirement text modified |
| CFG-013 This installation (renamed from This computer) | CFG-013.d | added; requirement text modified |
| CFG-007 | none | text: This installation |
| CFG-032 Your profile | CFG-032.a, CFG-032.b | new |
| SET-011, JOB-004, REL-001, REL-019, REL-022 (renamed), HLT-012 (renamed), HLT-014 | none | text: This installation |
| CFG-021 Logging in | CFG-021.b, CFG-021.c, CFG-021.d | added; requirement text modified |
| CFG-031 Offering a passkey | CFG-031.a, CFG-031.b, CFG-031.c | new |

No scenario is removed or renamed.

## Constitution check
- **P1 Local runtime**: WebAuthn runs between the browser and autodo. No new outbound host and no LLM egress. A
  synced passkey travels through the user's own password manager (iCloud Keychain, Google Password Manager);
  autodo sends nothing anywhere.
- **P2 Data never in the repo**: tests use a software authenticator with synthetic keys.
- **P8 Recoverable by design**: the password and the recovery key keep working; losing every passkey loses
  nothing. Passkey slots live in the vault header like the password slots, so a backup or another instance
  sharing the vault carries them along.
- **P12 Boring tech**: one new library, `webauthn` (Duo Labs' py_webauthn), for the WebAuthn checks, so no
  hand-written signature or attestation code. Recorded in ADR 0021.
- **P14 Configured in the UI**: adding and removing passkeys happens in the app.

It violates none.

## Out of scope
Passkey-only users without a password, and passkeys for the device pairing of the household server plan
(ADR 0019), which can reuse the passkey slot later.
