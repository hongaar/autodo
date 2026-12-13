## MODIFIED Requirements

### Requirement: CFG-013 This computer
This computer SHALL show the instance name, the address to open it at, whether the home network can reach it, the certificate with its end date and its CA download, the running version with "Check now" while the release check is on, the health checks (HLT-012), who can log in with how many passkeys each, the passkeys of the user who is looking with a way to add one on this device and to remove each (USR-010), and the audit log (USR-009).

#### Scenario: CFG-013.a Check now
- **GIVEN** the release check is on, `0.9.2` runs, and a fake `autodo.now` lists `0.9.2` as newest
- **WHEN** a user presses "Check now"
- **THEN** one check SHALL run (REL-019), and the row SHALL show the stamp "Up to date" with the time of the check

#### Scenario: CFG-013.b No check while it is off
- **GIVEN** the release check is off
- **WHEN** a user opens This computer
- **THEN** no "Check now" SHALL be offered, the row SHALL say the check is off with a way to turn it on, and the fake `autodo.now` SHALL have received nothing

#### Scenario: CFG-013.c Health in sentences
- **GIVEN** one warning check and the others fine
- **WHEN** a user opens This computer
- **THEN** every check SHALL be listed with Fine or Needs you, its summary and its fix hint, and the warning SHALL come first

#### Scenario: CFG-013.d Your passkeys
- **GIVEN** `alex` has a passkey named `Laptop` and `sam` has one passkey
- **WHEN** `alex` opens This computer
- **THEN** who can log in SHALL say `alex` has a password and 1 passkey and `sam` a password and 1 passkey, and
  `alex`'s passkeys SHALL list `Laptop` with its host name, when it was added and last used, and Remove

### Requirement: CFG-021 Logging in
The login and the recovery from the login screen SHALL follow USR-004, USR-005 and VLT-005, and SHALL return to
the screen the user asked for. The screen SHALL open on "Log in with a passkey", with a link to name and
password and back. It SHALL open on name and password, saying why, when the host name allows no passkey
(USR-010.c) or no passkey is for it, and when the browser has no passkeys.

#### Scenario: CFG-021.a Back where you were
- **GIVEN** a user without a session who opens `/money`
- **WHEN** the user logs in on the login screen
- **THEN** the browser SHALL show `/money`, and five wrong passwords in a row SHALL lock the name as USR-004 says

#### Scenario: CFG-021.b A passkey first
- **GIVEN** `alex` has a passkey on `localhost`, and no session
- **WHEN** the browser opens `/login` on `https://localhost:8443` and the user chooses "Log in with a passkey"
  and picks `alex`'s passkey
- **THEN** no name or password field SHALL have been shown, and the browser SHALL land on Today

#### Scenario: CFG-021.c Opened by an IP address
- **WHEN** the browser opens `/login` on `https://127.0.0.1:8443`
- **THEN** the screen SHALL show the name and password fields, no passkey button, and a line saying a passkey
  needs a host name

#### Scenario: CFG-021.d Opened at another address
- **GIVEN** `alex` has a passkey on `autodo-home.local` only, and `autodo.example.com` has been added to the
  host names, as when a vault is opened from a backup or on another machine
- **WHEN** the browser opens `/login` on `https://autodo.example.com`
- **THEN** the screen SHALL open on name and password with a line saying the passkeys are for another address,
  `alex`'s password SHALL log in, and the offer of CFG-031 SHALL follow in a browser not offered one before

## ADDED Requirements

### Requirement: CFG-031 Offering a passkey
On a host name that allows passkeys (USR-010), the app SHALL offer to add one, with Not now: at the end of a
fresh setting up (CFG-020), after the recovery sheet and before First run, and once per browser after a login
with name and password, before going where the user was going.

#### Scenario: CFG-031.a Offered once
- **GIVEN** `alex` has no passkey, and the browser has never been offered one
- **WHEN** `alex` logs in with name and password on `https://localhost:8443`, chooses Not now, logs out and logs
  in with name and password again
- **THEN** the offer SHALL be shown after the first login only, and both logins SHALL end on the screen asked for

#### Scenario: CFG-031.b Not after a passkey login
- **WHEN** `alex` logs in with a passkey
- **THEN** no offer SHALL be shown

#### Scenario: CFG-031.c At the end of setting up
- **GIVEN** a fresh container opened at `https://localhost:8443`
- **WHEN** a user sets up as in CFG-020.a, and after the recovery sheet adds a passkey
- **THEN** the vault header SHALL have a passkey slot for `alex` on `localhost`, and the user SHALL land on the
  hello screen of First run; choosing Not now instead SHALL land there too, with no passkey slot
