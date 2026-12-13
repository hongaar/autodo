# platform/users-and-audit Specification

## Purpose

Lets the people who share an instance manage their own accounts in the web UI, log in to unlock it, and see who did what on which machine, because every write is attributed to a user and an instance (constitution P11, P14).

## Requirements

### Requirement: USR-001 Adding users
A logged-in user SHALL be able to add a login in This computer (CFG-013) with a name and a password entered
twice. A user name SHALL be lowercase ASCII letters, digits and hyphens, start with a letter or digit, and be at
most 32 characters. A password SHALL be at least 12 characters. Adding a user SHALL add their key slot to the
vault (VLT-001).

#### Scenario: USR-001.a Adding a user
- **GIVEN** `alex` is logged in
- **WHEN** `alex` adds the user `sam` with the same 12-or-more-character password twice
- **THEN** This computer SHALL list `sam`, the audit log SHALL record the addition by `user:alex`, `sam` SHALL
  be able to log in, and the vault header SHALL have a slot for `sam`

#### Scenario: USR-001.b Invalid input is rejected
- **WHEN** the name is malformed or already taken, the password is shorter than 12 characters, or the two entries differ
- **THEN** the request SHALL be refused, and no user or slot SHALL be created or changed

### Requirement: USR-002 Setting a password
Any logged-in user SHALL be able to set a new password for any user, entered twice and following USR-001's rules. It SHALL replace that user's key slot and end every session of that user except the one making the change.

#### Scenario: USR-002.a Changing a password ends that user's sessions
- **GIVEN** `sam` has an active session
- **WHEN** `alex` sets a new valid password for `sam`
- **THEN** only the new password SHALL work for `sam`, `sam`'s session SHALL be ended, `alex`'s session SHALL continue, and the audit log SHALL record the change by `user:alex` for `sam` without any password

#### Scenario: USR-002.b Changing your own password
- **WHEN** `alex` sets a new valid password for `alex`
- **THEN** only the new password SHALL work for `alex`, and the session making the change SHALL continue

### Requirement: USR-003 Removing users
A logged-in user SHALL be able to remove any user except the last one. Removing a user SHALL delete their key slot and end their sessions. This computer SHALL say that the data key is not rotated, so a removed user who kept a copy of the data could still read it.

#### Scenario: USR-003.a Removing a user
- **GIVEN** the users `alex` and `sam`, and `sam` has an active session
- **WHEN** `alex` removes `sam` after confirming
- **THEN** `sam` SHALL no longer be listed or able to log in, the vault header SHALL have no slot for `sam`, `sam`'s session SHALL be ended, and records created by `sam` SHALL keep the actor `user:sam`

#### Scenario: USR-003.b The last user stays
- **GIVEN** `alex` is the only user
- **WHEN** someone tries to remove `alex`
- **THEN** the removal SHALL be refused, and nothing SHALL change

### Requirement: USR-004 Web login
The app SHALL require a user name and password. A successful login SHALL unlock the vault (VLT-002) and start a
session. Every failure SHALL get the same answer. Five failures for one user name within 15 minutes SHALL lock
that name out for 15 minutes. The lockout counters SHALL live in `/state`, outside the vault, and SHALL never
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

### Requirement: USR-005 Sessions
Every screen and every API endpoint except logging in, recovery, setting up (CTR-008), `/tls` with its CA
downloads (CTR-004), `/healthz` (CTR-007), the calendar feed (CAL-002) and the app's built files SHALL require a
valid session. Sessions SHALL be held in memory only, and SHALL end on logout, on a restart, after 12 hours
without a request, or 7 days after login, whichever comes first.

#### Scenario: USR-005.a Pages require a session
- **WHEN** a request without a valid session asks for a screen, or for an API endpoint that needs a session
- **THEN** the screen SHALL be redirected to `/login`, the API SHALL answer `401`, and no data SHALL be
  returned

#### Scenario: USR-005.b Logout ends the session
- **WHEN** a logged-in user logs out
- **THEN** the old cookie SHALL no longer grant access, and a logout event SHALL be recorded

#### Scenario: USR-005.c Expiry and restart
- **WHEN** a session has had no request for 12 hours, was started more than 7 days ago, or the instance has
  restarted since it started
- **THEN** its next API request SHALL answer `401`

### Requirement: USR-006 Every write is attributed
Every record autodo writes SHALL store its actor, the instance identifier and a UTC timestamp. The actor SHALL be `user:<name>` for a user's action, `job:<name>` for a scheduled or manually started job, `setup` for setting up, `recovery` for recovery, or `system` for the instance itself.

#### Scenario: USR-006.a A user's write
- **WHEN** `alex` changes a setting on the instance named `alex-laptop`
- **THEN** the stored change SHALL carry actor `user:alex`, the identifier of `alex-laptop` and its time in UTC

#### Scenario: USR-006.b A job's write
- **WHEN** the `sync` job records its run
- **THEN** the run SHALL carry actor `job:sync` and the instance identifier, whether the scheduler or a user started it, and a run started by a user SHALL also name that user

### Requirement: USR-008 Instance identity
Each instance SHALL get a random identifier when it is set up, and a name chosen when setting it up. The name SHALL be 1 to 64 printable characters and SHALL be changeable in Settings (`computer.name`). The identifier SHALL never change.

#### Scenario: USR-008.a Identity is kept
- **GIVEN** an instance set up with the name `alex-laptop`
- **WHEN** a user renames it to `alex-desktop` and the instance restarts
- **THEN** the identifier SHALL be unchanged, earlier records SHALL show the new name in the audit log, and the rename SHALL be recorded

### Requirement: USR-009 Changes in This computer
This computer (CFG-013) SHALL list the latest 100 events of logins, logouts, user changes, recovery, setting
changes and job runs, newest first, each with its time, actor and one line saying what happened. The server SHALL
send what happened as a code with its facts, and the line SHALL be written in the user's language. It SHALL never
show a password, key or other secret.

#### Scenario: USR-009.a Listing events
- **GIVEN** `alex` logged in, added `sam` and changed the LAN setting
- **WHEN** `alex` opens This computer
- **THEN** its changes SHALL show those three events newest first, each with its time, actor `user:alex` and a
  line saying what happened

#### Scenario: USR-009.b Changes in the user's language
- **GIVEN** the language `nl`, and `alex` added the todo `Pay the rent`
- **WHEN** `alex` opens the changes on This computer
- **THEN** the change SHALL say in Dutch that `alex` added the todo `Pay the rent`, and no change SHALL be shown
  as an English sentence
