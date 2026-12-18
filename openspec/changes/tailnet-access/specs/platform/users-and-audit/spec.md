## MODIFIED Requirements

### Requirement: USR-010 Passkeys
A logged-in user SHALL be able to add, see and remove their own passkeys: discoverable credentials with user
verification for the page's host name. One SHALL only be added when that host name is a DNS name served by the
certificate (CTR-004), or the tailnet name while the instance is open on the tailnet (WEB-006), and the passkey
gives a PRF output. Adding and removing SHALL be audited. Removing a user SHALL remove their passkeys; a new
password SHALL keep them.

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

#### Scenario: USR-010.h On the tailnet name
- **GIVEN** "Open on your tailnet" is on and `alex` is logged in on `https://autodo.example-tailnet.ts.net`
- **WHEN** `alex` adds a passkey from an authenticator that supports PRF, and later "Open on your tailnet" is off
- **THEN** the passkey SHALL be added for `autodo.example-tailnet.ts.net`, and while the switch is off asking to add one there SHALL be refused with `no_host_name`
