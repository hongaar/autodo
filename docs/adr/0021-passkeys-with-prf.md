# ADR 0021: Passkeys that unlock the vault, through PRF

- Status: accepted (owner approval 2026-12-13, change `passkey-login`)
- Date: 2026-12-13
- Amends: [ADR 0004](0004-stack.md) (`webauthn` joins the stack, Pillow becomes a runtime dependency)

## Context
The owner wants a passkey to be the default login, with the name carried by the passkey and the password as the
backup. autodo's data is encrypted under a data key that only a user's password (or the recovery key) unwraps
(VLT-001, VLT-002). A login that only checks a signature could not unlock the vault after a restart, so a passkey
alone would work only while someone had already logged in with a password.

## Options
1. **Signature only.** A passkey proves who you are; the vault still needs a password after every restart.
2. **A server-held key.** Keep the data key wrapped under a key stored next to the vault. Breaks P2: whoever
   copies the state can read everything.
3. **The WebAuthn PRF extension.** The authenticator derives a 32-byte secret from a salt autodo gives it. A
   passkey slot in the vault header wraps the data key under a key derived from that secret, like a password slot.

## Decision
Option 3.
- A passkey is a discoverable credential with user verification, for the host name the page was opened at
  (`localhost` or a name in `computer.hostnames`; never an IP address). It is added only when it gives a PRF
  output (`no_prf` otherwise).
- Its slot holds the credential id, the public key, the sign count, the host name, the label, the PRF salt and the
  data key wrapped with AES-256-GCM under `HKDF-SHA256(prf_output, salt=vault_id, info="autodo passkey slot " +
  slot_id)`, with vault and slot id as associated data. The PRF output and the derived key are never stored.
- Every user keeps a password, which cannot be removed. A passkey is bound to its host name, and host names change
  (a vault opened from a backup, the household server of ADR 0019), so the password and the recovery key are what
  keep a user from being locked out. Passkeys for an address no longer used stay listed as Not in use.
- **Library:** Duo Labs' [`webauthn`](https://github.com/duo-labs/py_webauthn) (BSD-3-Clause) checks the
  ceremonies: challenge, origin, relying party, user verification and signature. It does not model PRF, which
  autodo adds to the options itself. Tests use a software authenticator.
- **Profile picture:** Pillow, already used by the tests, becomes a runtime dependency to check an uploaded picture
  and store it as a 256 px WebP in the encrypted object store.

## Consequences
- Logging in with a passkey needs a host name on the certificate; opened by IP address, the login is name and
  password, with a line that says why.
- Authenticators without PRF (some older security keys, some password managers) cannot be used. The login says so
  when adding one.
- The header format gains a `passkeys` list; before v1.0.0 that needs no migration.
