# Design: passkey login

## Ceremonies
- **Adding** (logged in): `POST /api/office/profile/passkeys/options` returns creation options: relying party id = the request's
  host name, user handle = the first 16 bytes of HMAC-SHA256 of the user name under the vault id (stable per vault, never the name), resident key
  required, user verification required, ES256 and RS256, and the PRF extension with `eval.first` = the
  vault's passkey salt (below). The browser creates the credential and evaluates PRF in the same call (or, where a
  browser only reports `prf.enabled`, the app does one `get()` with that salt right after). `POST /api/office/profile/passkeys`
  sends the attestation response, the PRF output and a label. autodo checks the response (`webauthn`
  library, attestation `none`), refuses it without a 32-byte PRF output (`no_prf`), then writes the slot.
- **Logging in** (no session): `POST /api/firstrun/passkey/options` returns request options with an empty
  `allowCredentials` (discoverable), user verification required, and PRF `eval` with the vault's passkey salt
  (`evalByCredential` needs an allow list, which a discoverable login has not; each passkey's own secret still makes
  its output its own). `POST /api/firstrun/passkey` sends the assertion and the PRF output. autodo finds the slot by
  credential id, checks the signature, origin, relying party, challenge and user verification, then derives the
  wrap key and unwraps the data key. Only then does it start a session, as for a password.
- Challenges are random 32 bytes, kept in memory for 5 minutes, single use, bound to the purpose and (for
  adding) to the session.

## The passkey slot
In the vault header, next to the password slots, one entry per passkey: slot id, user, credential id, public
key (COSE), sign count, host name, label, added and last-used times, PRF salt, and the data key wrapped with
AES-256-GCM under `HKDF-SHA256(prf_output, salt=vault_id, info="autodo passkey slot " + slot_id)`, with the
vault and slot id as associated data, the same binding as the password slots (VLT-001.c). The PRF output and
the derived key are never stored. The public key is not secret, but the Back office API still returns only
label, host name and times (CFG-015).

## Host names
WebAuthn needs a relying party id that is a DNS name. `localhost` and every name in `computer.hostnames` qualify;
an IP address does not. The login screen asks `GET /api/firstrun/passkey/possible`, which says whether the
request's host is a DNS name served by the certificate, whether any passkey slot is for that host, and whether
some passkey is for another host only (the line of CFG-021.d). It opens on
name and password when either is false, or when the browser has no `PublicKeyCredential`. Saying whether a host
has passkeys tells a client on the home network no more than the login button would.

A passkey cannot move to another host name. Host names change (a vault opened from a backup or by another
instance, the household server of ADR 0019), so the password and the recovery key are what keep a user from being
locked out: a user always has a password, and slots for a host name no longer in `computer.hostnames` stay in the
header, marked in Your profile, until the user removes them.

## Lockout
A failed passkey login for a known credential counts as a failure for its user (USR-004.c), and a locked user's
passkey is refused with `locked`. An unknown credential gets the generic answer and counts for no one.

## Ports and adapters
Core gets the slot maths (derive, wrap, unwrap) in the vault code next to the password slots, and the rules
(which hosts allow passkeys). The WebAuthn checks sit in an adapter that wraps the `webauthn` library, so core
never imports it. The web adapter adds the endpoints above. Nothing leaves the machine.

## Tests
A software authenticator in the test helpers makes real ES256 credentials and a PRF via HMAC-SHA256, so the API
tests run the whole ceremony. Browser tests use Chromium's virtual authenticator (CDP `WebAuthn.addVirtualAuthenticator`
with `hasResidentKey`, `hasUserVerification` and `hasPrf`).

## Profile picture
`PUT /api/office/profile/picture` takes the file; Pillow checks the type, crops the centre square and stores a 256 px
WebP in the object store, encrypted (VLT-003), one per user. `GET /api/office/installation/logins/{name}/picture` serves it to a
logged-in user only. Without a picture the app draws the initial of `you.name`.
