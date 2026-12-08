## ADDED Requirements

### Requirement: REL-017 The release check is asked during setup
The setup wizard SHALL ask whether autodo may check for new releases, saying what the check sends, with Keep on preselected and Turn off. Nothing SHALL be sent until a user has kept it on or turned it on. Any user SHALL be able to change it later on Settings › This computer › Updates. Each answer and change SHALL be stored in `/state` and audited. While on, the connections page SHALL list `autodo.now` as its declared host.

#### Scenario: REL-017.a Asked during setup
- **GIVEN** a fresh instance
- **WHEN** `alex` finishes the cloud storage step of the setup wizard
- **THEN** the updates step SHALL explain the release check with Keep on selected, and a recording fake of `autodo.now` SHALL have received nothing

#### Scenario: REL-017.b Keep on is audited and declares the host
- **WHEN** `alex` answers Keep on
- **THEN** the audit log SHALL record `alex`'s answer, `alex` SHALL land on Home, the connections page SHALL list `autodo.now` as the release check's host, the Settings home SHALL say the release check is on, and the first check SHALL run

#### Scenario: REL-017.c Turn off
- **WHEN** `sam` answers Turn off in the setup wizard, or later turns the check off on the Updates page
- **THEN** the audit log SHALL record it, the connections page SHALL NOT list `autodo.now`, and no request SHALL be sent

#### Scenario: REL-017.d Not answered
- **GIVEN** an instance whose setup recorded no answer to the updates step
- **WHEN** a user opens the Updates page
- **THEN** it SHALL show the release check as off, and no request SHALL have been sent

### Requirement: REL-018 What the release check sends
A release check SHALL make one anonymous HTTPS `GET https://autodo.now/releases.json`: no query string, cookie or credential, and the fixed `User-Agent: autodo`. Its client SHALL reach only `autodo.now`, refuse other hosts and redirects before sending, time out after 10 seconds and read at most 64 KiB. While the check is off or unanswered, or while the running version is `0.0.0`, the app SHALL send nothing to `autodo.now`.

#### Scenario: REL-018.a Exactly one anonymous request
- **GIVEN** the release check is on and the running version is `1.1.0`
- **WHEN** a check runs against a recording fake of `autodo.now`
- **THEN** the fake SHALL have received exactly one request, `GET /releases.json` with no query string, no `Cookie` or `Authorization` header and `User-Agent: autodo`, and no header or path SHALL contain `1.1.0`, the instance name or a user name

#### Scenario: REL-018.b Nothing is sent while off
- **GIVEN** the release check is turned off
- **WHEN** the instance starts, runs its daily jobs and a user opens Home
- **THEN** a recording fake of `autodo.now` SHALL have received nothing

#### Scenario: REL-018.c Other hosts and redirects are refused
- **GIVEN** the release check is on
- **WHEN** its client is asked to reach `other.example.net`, or `autodo.now` answers with a redirect to `other.example.net`
- **THEN** the request SHALL fail as refused, the redirect SHALL NOT be followed, and a server listening as `other.example.net` SHALL receive nothing

#### Scenario: REL-018.d An unreleased build never checks
- **GIVEN** the release check is on and the running version is `0.0.0`
- **WHEN** a check would run
- **THEN** no request SHALL be sent, and the Updates page SHALL say that a development build is not checked

### Requirement: REL-019 When the release check runs and what it keeps
While on, the check SHALL run at start, as the daily `release-check` job and on Check now. It SHALL compare the running version with the newest one `releases.json` lists for the chosen channel (REL-021), and keep in `/state` the time, the outcome and any newer version with its changelog URL. A failed request or malformed answer SHALL be kept as a failed check with its reason, and not retried before the next start, daily run or Check now.

#### Scenario: REL-019.a A newer stable release is found
- **GIVEN** the running version is `1.1.0` and `releases.json` lists `stable` `1.2.0` and `next` `1.3.0-rc.1`
- **WHEN** a check runs
- **THEN** it SHALL keep `1.2.0` as available, with the changelog URL `https://autodo.now/changelog/#v1.2.0`, and the Updates page SHALL show the time of the check and that `1.2.0` is available

#### Scenario: REL-019.b Up to date
- **GIVEN** the running version is `1.2.0` and `releases.json` lists `stable` `1.2.0`
- **WHEN** a check runs
- **THEN** it SHALL keep no available version, and the Updates page SHALL say autodo is up to date as of the time of the check

#### Scenario: REL-019.c A failed check is shown, not retried
- **GIVEN** a check found `1.2.0` available earlier
- **WHEN** a later check gets a server error, times out, or receives a `releases.json` without a valid version for the channel
- **THEN** the Updates page SHALL say the last check failed, with its time and reason, the earlier `1.2.0` SHALL stay available, and no further request SHALL be sent until the next start, daily run or Check now

#### Scenario: REL-019.d Check now
- **GIVEN** the release check is on
- **WHEN** a user presses Check now on the Updates page
- **THEN** one check SHALL run, the page SHALL show its outcome, and the job run SHALL be recorded like any other job

### Requirement: REL-020 Notice of a newer release
While a newer version is available and the release check is on, Home SHALL show each user a dismissible panel saying that autodo `<version>` is available, linking to its changelog URL and giving the upgrade command `autodo upgrade`. The app SHALL NOT download or install anything. Dismissing the panel SHALL hide it for that user until a newer version than the dismissed one is available. Turning the release check off SHALL forget the kept result and hide the panel for everyone.

#### Scenario: REL-020.a The notice on Home
- **GIVEN** the release check is on and `1.2.0` is available while `1.1.0` runs
- **WHEN** `alex` opens Home
- **THEN** a panel SHALL say that autodo `1.2.0` is available, link to `https://autodo.now/changelog/#v1.2.0` and show `autodo upgrade`

#### Scenario: REL-020.b Dismissed per user and version
- **GIVEN** `alex` dismissed the panel for `1.2.0`
- **WHEN** `alex` and `sam` open Home, and later a check finds `1.3.0`
- **THEN** `alex` SHALL see no panel and `sam` SHALL see it for `1.2.0`; after the later check both SHALL see it for `1.3.0`

#### Scenario: REL-020.c Turning the check off clears it
- **GIVEN** `1.2.0` is available and shown on Home
- **WHEN** a user turns the release check off
- **THEN** no user SHALL see the panel, the Updates page SHALL show no available version, and the connections page SHALL NOT list `autodo.now`

### Requirement: REL-021 Choosing the channel
A user SHALL be able to pick the channel the release check follows, `stable` or `next`, on the Updates page. Until one is picked it SHALL be the running version's channel. A change SHALL be audited and SHALL forget a kept version that is not on the new channel.

#### Scenario: REL-021.a The channel defaults to the running version's
- **GIVEN** the running version is `1.2.0-rc.1`, no channel was picked, and `releases.json` lists `stable` `1.1.0` and `next` `1.2.0-rc.2`
- **WHEN** a check runs
- **THEN** the Updates page SHALL show channel `next`, and the check SHALL keep `1.2.0-rc.2` as available

#### Scenario: REL-021.b Picking a channel
- **GIVEN** the running version is `1.1.0` and `releases.json` lists `stable` `1.1.0` and `next` `1.2.0-rc.1`
- **WHEN** `alex` picks channel `next` on the Updates page and presses Check now
- **THEN** the audit log SHALL record the change, the check SHALL keep `1.2.0-rc.1` as available, and picking `stable` again SHALL forget it
