## RENAMED Requirements

- FROM: `### Requirement: USR-009 Changes in This computer`
- TO: `### Requirement: USR-009 Changes in This installation`

## MODIFIED Requirements

### Requirement: USR-001 Adding users
A logged-in user SHALL be able to add a login in This installation (CFG-013) with a name and a password entered
twice. A user name SHALL be lowercase ASCII letters, digits and hyphens, start with a letter or digit, and be at
most 32 characters. A password SHALL be at least 12 characters. Adding a user SHALL add their key slot to the
vault (VLT-001).

#### Scenario: USR-001.a Adding a user
- **GIVEN** `alex` is logged in
- **WHEN** `alex` adds the user `sam` with the same 12-or-more-character password twice
- **THEN** This installation SHALL list `sam`, the audit log SHALL record the addition by `user:alex`, `sam` SHALL
  be able to log in, and the vault header SHALL have a slot for `sam`

#### Scenario: USR-001.b Invalid input is rejected
- **WHEN** the name is malformed or already taken, the password is shorter than 12 characters, or the two entries differ
- **THEN** the request SHALL be refused, and no user or slot SHALL be created or changed

### Requirement: USR-003 Removing users
A logged-in user SHALL be able to remove any user except the last one. Removing a user SHALL delete their key slot and end their sessions. This installation SHALL say that the data key is not rotated, so a removed user who kept a copy of the data could still read it.

#### Scenario: USR-003.a Removing a user
- **GIVEN** the users `alex` and `sam`, and `sam` has an active session
- **WHEN** `alex` removes `sam` after confirming
- **THEN** `sam` SHALL no longer be listed or able to log in, the vault header SHALL have no slot for `sam`, `sam`'s session SHALL be ended, and records created by `sam` SHALL keep the actor `user:sam`

#### Scenario: USR-003.b The last user stays
- **GIVEN** `alex` is the only user
- **WHEN** someone tries to remove `alex`
- **THEN** the removal SHALL be refused, and nothing SHALL change

### Requirement: USR-004 Web login
A login SHALL take a passkey (USR-010) or a user name and password, unlock the vault (VLT-002) and start a
session. Every failure SHALL get the same answer. Five failures for one user name within 15 minutes SHALL lock
that name out for 15 minutes, passkeys included; a failed passkey login counts for its user. The lockout counters SHALL live in `/state`, outside the vault, and SHALL never
hold a password.

#### Scenario: USR-004.a Successful login
- **WHEN** a user submits correct credentials on the login screen
- **THEN** a session cookie that is `HttpOnly`, `Secure` and `SameSite=Strict` SHALL be set, the browser SHALL
  land on Today, and a login event SHALL be recorded for actor `user:<name>`

#### Scenario: USR-004.b Failed login
- **WHEN** a user submits a wrong password or an unknown user name
- **THEN** the answer SHALL be the same in both cases, and no session SHALL be started

#### Scenario: USR-004.c Lockout after repeated failures
- **WHEN** five logins for the same user name fail within 15 minutes
- **THEN** further logins for that name SHALL be refused for 15 minutes even with the correct password, with
  the code `locked`, also across a restart

#### Scenario: USR-004.d Logging in with a passkey
- **GIVEN** `alex` has added a passkey on `autodo.example.com`, and the instance has restarted
- **WHEN** a browser on `https://autodo.example.com` asks to log in with a passkey and `alex`'s passkey answers
  with user verification
- **THEN** the vault SHALL be unlocked, a session cookie as in USR-004.a SHALL be set without any user name having
  been sent, and a login event SHALL be recorded for actor `user:alex`, saying it was a passkey

#### Scenario: USR-004.e A passkey login that fails
- **WHEN** a passkey login sends an unknown credential, a wrong signature, a challenge that was not issued or was
  used before, an assertion without user verification, or the wrong PRF output
- **THEN** the answer SHALL be the same as in USR-004.b, no session SHALL be started, and the vault SHALL stay as
  it was


### Requirement: USR-009 Changes in This installation
This installation (CFG-013) SHALL list the latest 100 events of logins, logouts, user changes, recovery, setting
changes and job runs, newest first, each with its time, actor and a summary. It SHALL never show a password,
key or other secret.

#### Scenario: USR-009.a Listing events
- **GIVEN** `alex` logged in, added `sam` and changed the LAN setting
- **WHEN** `alex` opens This installation
- **THEN** its changes SHALL show those three events newest first, each with its time, actor `user:alex` and a
  summary

## ADDED Requirements

### Requirement: USR-010 Passkeys
A logged-in user SHALL be able to add, see and remove their own passkeys: discoverable credentials with user
verification for the page's host name. One SHALL only be added when that host name is a DNS name served by the
certificate (CTR-004) and the passkey gives a PRF output. Adding and removing SHALL be audited. Removing a user
SHALL remove their passkeys; a new password SHALL keep them.

#### Scenario: USR-010.a Adding a passkey
- **GIVEN** `alex` is logged in on `https://autodo.example.com`
- **WHEN** `alex` adds a passkey from an authenticator that supports PRF, and names it `Laptop`
- **THEN** the vault header SHALL have a passkey slot for `alex` on `autodo.example.com`, Your profile SHALL list
  `Laptop` with its host name and the day it was added, and the audit log SHALL record the addition by `user:alex`

#### Scenario: USR-010.b A passkey without PRF
- **WHEN** `alex` tries to add a passkey from an authenticator that gives no PRF output
- **THEN** it SHALL be refused with the code `no_prf`, and nothing SHALL be written to the vault header

#### Scenario: USR-010.c Not on an IP address
- **WHEN** `alex` asks to add a passkey on a page opened at `https://192.168.1.20:8443`
- **THEN** it SHALL be refused with the code `no_host_name`, and no options SHALL be issued

#### Scenario: USR-010.d Removing a passkey
- **GIVEN** `alex` has two passkeys
- **WHEN** `alex` removes one of them
- **THEN** its slot SHALL be gone from the vault header, logging in with it SHALL fail as in USR-004.e, the other
  SHALL still log in, and the audit log SHALL record the removal by `user:alex`

#### Scenario: USR-010.e Removing a user removes their passkeys
- **GIVEN** `sam` has a passkey
- **WHEN** `alex` removes the user `sam`
- **THEN** the vault header SHALL hold no passkey slot for `sam`, and that passkey SHALL no longer log in

#### Scenario: USR-010.f A new password keeps the passkeys
- **GIVEN** `alex` has a passkey
- **WHEN** a new password is set for `alex`
- **THEN** the passkey SHALL still log `alex` in

#### Scenario: USR-010.g A passkey for an address no longer used
- **GIVEN** `alex` has a passkey on `autodo-home.local`, and that name is removed from `computer.hostnames`
- **WHEN** `alex` opens Your profile
- **THEN** the passkey SHALL still be listed, marked as being for an address autodo is no longer opened at,
  with Remove, and `alex`'s password SHALL still log in; a user SHALL never be left without a password

### Requirement: USR-011 Profile
Each user SHALL have a profile: the name autodo calls them by (`you.name`, CFG-023) and an optional picture.
Only the user SHALL change their own profile. A picture SHALL be a JPEG, PNG or WebP of at most 5 MB, stored as a
256 by 256 pixel square, encrypted like every other object (VLT-003), and served only to a logged-in user.

#### Scenario: USR-011.a Adding a picture
- **GIVEN** `alex` is logged in
- **WHEN** `alex` sets a 1200 by 800 pixel JPEG as the picture
- **THEN** a 256 by 256 pixel picture SHALL be shown for `alex` in Your profile and in This installation, the stored
  object SHALL be encrypted, and the audit log SHALL record the change by `user:alex`

#### Scenario: USR-011.b A picture that is refused
- **WHEN** `alex` sends a file that is not a JPEG, PNG or WebP image, or is larger than 5 MB
- **THEN** it SHALL be refused with the code `bad_picture`, and the earlier picture SHALL stay

#### Scenario: USR-011.c Without a picture
- **GIVEN** `sam` has no picture and the name `Sam`
- **WHEN** a user opens This installation
- **THEN** `sam` SHALL be shown with the initial `S`, and asking for `sam`'s picture SHALL answer `404`
