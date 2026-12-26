## ADDED Requirements

### Requirement: CFG-049 Logbook
The Logbook section SHALL show the logbook (USR-015) by day, newest first, each line with its time and its kind, with a filter for the kind (All, Settings, Connections, Logins, Backups, and Mail, papers, todos), Show older while there are older days, and a link to Put away for what autodo did. A filter with nothing to show SHALL say so.

#### Scenario: CFG-049.a Filtering by kind
- **GIVEN** `alex` logged in, turned on access from the home network and marked a todo done
- **WHEN** a user opens the Logbook and picks Logins
- **THEN** only the login SHALL be shown, and picking All SHALL show the three lines newest first

#### Scenario: CFG-049.b Older days
- **GIVEN** more logbook lines than one answer holds
- **WHEN** a user presses Show older until it is gone
- **THEN** every line SHALL have been shown once, down to the first day

#### Scenario: CFG-049.c To what autodo did
- **WHEN** a user presses Open Put away in the Logbook
- **THEN** the receipt SHALL open

## MODIFIED Requirements

### Requirement: CFG-007 The Back office home
The Back office (`/office`, opened from your menu, UIX-027) SHALL use the plain `sheet` background with no area paper and no rail, and offer "Back to Today". It SHALL list nine sections in this order: What I may do, What I know, Connections, Areas, Regional settings, Privacy, This installation, Logbook, Settings, each with one state line that the API works out from data the instance already keeps.

#### Scenario: CFG-007.a State at a glance
- **GIVEN** an instance with 12 logbook lines since yesterday, the last one today at `11:36`, the mailbox `alex@example.com` reachable and `studio@example.com` needing a new sign-in, and 3 settings that differ from their defaults
- **WHEN** `alex` opens the Back office from the avatar menu
- **THEN** the nine sections SHALL be listed in order, Logbook SHALL say 12 lines since yesterday and when the last one was, Connections SHALL say that one mailbox needs you, and Settings SHALL say that 3 settings differ from how they came

#### Scenario: CFG-007.b Plain and apart from the daily app
- **GIVEN** the area `Household` chosen in the area switch
- **WHEN** a user opens the Back office on a phone and on a wide screen
- **THEN** the page SHALL have the `sheet` background and no area paper, the bottom bar and the rail SHALL NOT be shown, the sections SHALL be a list on the phone and a menu on the left on the wide screen, and "Back to Today" SHALL return to Today with `Household` still chosen

### Requirement: CFG-013 This installation
This installation SHALL show the instance name, the address to open it at, whether the home network can reach it, the certificate with its end date and its CA download, the running version with "Check now" while the release check is on, the health checks (HLT-012), and who can log in, each with their picture or initial (USR-011) and how many passkeys they have (USR-010). What changed is in the Logbook (CFG-049).

#### Scenario: CFG-013.a Check now
- **GIVEN** the release check is on, `0.9.2` runs, and a fake `autodo.now` lists `0.9.2` as newest
- **WHEN** a user presses "Check now"
- **THEN** one check SHALL run (REL-019), and the row SHALL show the stamp "Up to date" with the time of the check

#### Scenario: CFG-013.b No check while it is off
- **GIVEN** the release check is off
- **WHEN** a user opens This installation
- **THEN** no "Check now" SHALL be offered, the row SHALL say the check is off with a way to turn it on, and the fake `autodo.now` SHALL have received nothing

#### Scenario: CFG-013.c Health in sentences
- **GIVEN** one warning check and the others fine
- **WHEN** a user opens This installation
- **THEN** every check SHALL be listed with Fine or Needs you, its summary and its fix hint, and the warning SHALL come first

#### Scenario: CFG-013.d Who can log in
- **GIVEN** `alex` has two passkeys and `sam` none
- **WHEN** `alex` opens This installation
- **THEN** who can log in SHALL show `Alex` with 2 passkeys and a link to Your profile, and `Sam` with no passkey,
  Set a new password and Remove

## REMOVED Requirements

### Requirement: CFG-008 What I did
**Reason**: it listed the same actions as the receipt, one by one. The receipt is the one list of what autodo did, with the same reason, filters and Put it back (ACT-009 to ACT-013).
**Migration**: none. `/office/did` is gone; Put away on Today opens the receipt.
