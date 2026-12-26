# platform/users-and-audit Specification

## Purpose

Lets the people who share an instance manage their own accounts in the web UI, log in to unlock it, and see who did what on which machine, because every write is attributed to a user and an instance (constitution P11, P14).

## Requirements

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

### Requirement: USR-005 Sessions
Every screen and every API endpoint except logging in, recovery, setting up (CTR-008), `/tls` with its CA
downloads (CTR-004), `/healthz` (CTR-007), the calendar feed (CAL-002), a phone's
question for news (USR-014) and the app's built files SHALL require a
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

### Requirement: USR-012 Add a phone
Your profile SHALL offer Add a phone, showing a code for the autodo app that holds the address a phone can reach:
the tailnet name while the instance is open on the tailnet, else its LAN name while LAN access is on, plus the
instance CA certificate's fingerprint where that address uses it. The code SHALL hold no secret.

#### Scenario: USR-012.a Open on the tailnet
- **GIVEN** the instance is open on the tailnet as `https://autodo.example-tailnet.ts.net`
- **WHEN** `alex` chooses Add a phone
- **THEN** the code SHALL hold that address and no fingerprint

#### Scenario: USR-012.b On the LAN with the instance's own certificate
- **GIVEN** LAN access is on as `https://autodo-home.local` and the tailnet is off
- **WHEN** `alex` chooses Add a phone
- **THEN** the code SHALL hold that address and the instance CA certificate's fingerprint

#### Scenario: USR-012.c Only on this computer
- **GIVEN** neither LAN access nor the tailnet is on
- **WHEN** `alex` chooses Add a phone
- **THEN** no code SHALL show, and the sheet SHALL say how to turn on "Open on your tailnet"

### Requirement: USR-013 A session per address
Instances opened on one host name at different ports SHALL keep separate sessions in one browser, although a
browser shares its cookies between ports.

#### Scenario: USR-013.a Two instances on one host name
- **GIVEN** a user logged in to an instance at `https://localhost:8443`
- **WHEN** the same browser sets up, logs out of and logs in to another instance at `https://localhost:8444`
- **THEN** the session at `https://localhost:8443` SHALL stay valid throughout, and each instance SHALL accept only
  its own session

### Requirement: USR-014 Your phones
A logged-in user SHALL be able to register the phone the app runs on, and to see and remove their phones in Your
profile. Registering SHALL give the phone a key once; autodo SHALL keep only its hash. The key SHALL be accepted for
one question only: is there news. The answer SHALL say how many things wait on Today in all areas, with one opaque
mark for each, and nothing about what they are. Registering and removing SHALL be audited.

#### Scenario: USR-014.a Registering a phone
- **GIVEN** `alex` is logged in on the app of a phone named `Pixel 8`
- **WHEN** the app registers the phone
- **THEN** it SHALL get a key, Your profile SHALL list `Pixel 8` for `alex` with the day it was added, the stored record SHALL not hold the key, and the audit log SHALL record it by `user:alex`

#### Scenario: USR-014.b Asking for news
- **GIVEN** two things wait on Today, one titled `Pay the rent`
- **WHEN** the phone asks for news with its key and no session
- **THEN** the answer SHALL say 2 with two marks that stay the same for the same thing, it SHALL hold no title, name, amount or area, and Your profile SHALL show when the phone last asked

#### Scenario: USR-014.c Removing a phone
- **GIVEN** `alex` has registered `Pixel 8`
- **WHEN** `alex` removes it in Your profile
- **THEN** its key SHALL answer `401` from then on, the sheet SHALL have said that a passkey on a lost phone has to be removed too, and the audit log SHALL record the removal by `user:alex`

#### Scenario: USR-014.d The key does nothing else
- **WHEN** a phone's key is sent to any other API endpoint that needs a session
- **THEN** the answer SHALL be `401` and nothing SHALL change

#### Scenario: USR-014.e While autodo is locked
- **GIVEN** the instance has restarted and nobody has unlocked it
- **WHEN** a phone asks for news
- **THEN** the answer SHALL say only that autodo is locked, whatever key was sent

#### Scenario: USR-014.f A user is removed
- **GIVEN** `sam` has registered a phone
- **WHEN** `alex` removes the user `sam`
- **THEN** that phone's key SHALL answer `401`

### Requirement: USR-015 The logbook
The logbook SHALL list what changed in autodo itself and what people did: the audit events of settings, connections, logins, logouts, users and recovery, of a person's own changes to mail, papers, todos and what autodo knows, and the backups. Each line SHALL carry its time, its actor, its kind (`settings`, `connections`, `logins`, `backups` or `items`) and what happened as a code with its facts, and SHALL be written in the user's language. A line SHALL never show a password, key or other secret.

#### Scenario: USR-015.a Listing events
- **GIVEN** `alex` logged in, added `sam` and changed the LAN setting
- **WHEN** `alex` opens the Logbook
- **THEN** it SHALL show those three events newest first, each with its time, actor `user:alex`, its kind and a line saying what happened

#### Scenario: USR-015.b In the user's language
- **GIVEN** the language `nl`, and `alex` added the todo `Pay the rent`
- **WHEN** `alex` opens the Logbook
- **THEN** the line SHALL say in Dutch that `alex` added the todo `Pay the rent`, and no line SHALL be shown as an English sentence

### Requirement: USR-016 One line a day for what repeats
The backups made on one day SHALL be one logbook line with their number and the time of the last one, and so SHALL the backups that did not work, and the fetches of one user's calendar feed by one client. Days SHALL be the days of the user's time zone.

#### Scenario: USR-016.a Backups of a day
- **GIVEN** 9 backups made yesterday, the last at `21:00`, one that did not work, and 4 made today
- **WHEN** a user opens the Logbook
- **THEN** yesterday SHALL have one line for 9 backups with `21:00` and one for the backup that did not work, and today one line for 4

#### Scenario: USR-016.b Calendar fetches of a day
- **GIVEN** a calendar app fetched the feed of `alex` 11 times today, and another app fetched it once
- **WHEN** a user opens the Logbook
- **THEN** today SHALL have one line for the 11 fetches and one for the other app

### Requirement: USR-017 Going back in the logbook
The logbook SHALL be given in whole days, newest first, with where the older days start while there are any, and SHALL be filterable by kind over all of it, not only over the days shown.

#### Scenario: USR-017.a A busy day hides nothing
- **GIVEN** a login two days ago, and since then more events of `alex` on mails than one answer holds
- **WHEN** a user asks for the kind `logins`
- **THEN** the login SHALL be in the first answer

#### Scenario: USR-017.b No day is cut in two
- **GIVEN** more events than one answer holds, spread over three days
- **WHEN** the older days are asked for until there are none
- **THEN** each day SHALL come in one answer, and every event SHALL have come once

### Requirement: USR-018 What the logbook leaves out
What autodo did or proposed with an item SHALL NOT be a line in the logbook, since the receipt has it (ACT-009). The audit log itself SHALL keep every event. Every code an audit event can have SHALL have one kind or be left out by name.

#### Scenario: USR-018.a autodo's own work is not repeated
- **GIVEN** the assistant filed 14 mails on its own and proposed a rename, and `alex` said no to the rename
- **WHEN** `alex` opens the Logbook
- **THEN** it SHALL have a line for `alex` saying no, and none for the 14 mails or for the proposal, and the audit log SHALL still hold an event for each

#### Scenario: USR-018.b Every code has its place
- **WHEN** the codes an audit event can have are compared with the logbook's kinds
- **THEN** every code SHALL have exactly one kind or be named as left out
