## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: USR-010 Passkeys
A logged-in user SHALL be able to add, see and remove their own passkeys: discoverable credentials with user
verification for the page's host name. One SHALL only be added when that host name is a DNS name served by the
certificate (CTR-004) and the passkey gives a PRF output. Adding and removing SHALL be audited. Removing a user
SHALL remove their passkeys; a new password SHALL keep them.

#### Scenario: USR-010.a Adding a passkey
- **GIVEN** `alex` is logged in on `https://autodo.example.com`
- **WHEN** `alex` adds a passkey from an authenticator that supports PRF, and names it `Laptop`
- **THEN** the vault header SHALL have a passkey slot for `alex` on `autodo.example.com`, This computer SHALL list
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
- **WHEN** `alex` opens This computer
- **THEN** the passkey SHALL still be listed, marked as being for an address autodo is no longer opened at,
  with Remove, and `alex`'s password SHALL still log in; a user SHALL never be left without a password
