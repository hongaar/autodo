## ADDED Requirements

### Requirement: REL-017 The release check is opt-in
The release check SHALL be a setting on the Settings › This computer › Updates page, off by default on new and existing instances, that any logged-in user can turn on or off. Each change SHALL be stored in `/state` and audited. While it is on, the connections page SHALL list `autodo.now` as its declared host, and the Settings home SHALL say it is on and when it last checked.

#### Scenario: REL-017.a Off by default
- **GIVEN** a freshly set up instance, and an instance upgraded from a version without the release check
- **WHEN** a user opens Settings › This computer › Updates on either
- **THEN** the release check SHALL be off, and the connections page SHALL NOT list `autodo.now`

#### Scenario: REL-017.b Turning it on is audited and declares the host
- **WHEN** `alex` turns the release check on
- **THEN** the audit log SHALL record that `alex` turned it on, the connections page SHALL list `autodo.now` as the release check's host, and the Settings home SHALL say the release check is on

### Requirement: REL-018 What the release check sends
A release check SHALL make one anonymous HTTPS `GET https://autodo.now/releases.json`: no query string, cookie or credential, and the fixed `User-Agent: autodo`. Its client SHALL reach only `autodo.now`, refuse other hosts and redirects before sending, time out after 10 seconds and read at most 64 KiB. While the check is off, or the running version is `0.0.0`, the app SHALL send nothing to `autodo.now`.

#### Scenario: REL-018.a Exactly one anonymous request
- **GIVEN** the release check is on and the running version is `1.1.0`
- **WHEN** a check runs against a recording fake of `autodo.now`
- **THEN** the fake SHALL have received exactly one request, `GET /releases.json` with no query string, no `Cookie` or `Authorization` header and `User-Agent: autodo`, and no header or path SHALL contain `1.1.0`, the instance name or a user name

#### Scenario: REL-018.b Nothing is sent while off
- **GIVEN** the release check is off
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
While on, the check SHALL run at start, as the daily `release-check` job and on Check now. It SHALL compare the running version with the newest one `releases.json` lists for the running version's channel, and keep in `/state` the time, the outcome and any newer version with its changelog URL. A failed request or malformed answer SHALL be kept as a failed check with its reason, and not retried before the next start, daily run or Check now.

#### Scenario: REL-019.a A newer stable release is found
- **GIVEN** the running version is `1.1.0` and `releases.json` lists `stable` `1.2.0` and `next` `1.3.0-rc.1`
- **WHEN** a check runs
- **THEN** it SHALL keep `1.2.0` as available, with the changelog URL `https://autodo.now/changelog/#v1.2.0`, and the Updates page SHALL show the time of the check and that `1.2.0` is available

#### Scenario: REL-019.b A release candidate follows `next`
- **GIVEN** the running version is `1.2.0-rc.1` and `releases.json` lists `stable` `1.1.0` and `next` `1.2.0-rc.2`
- **WHEN** a check runs
- **THEN** it SHALL keep `1.2.0-rc.2` as available

#### Scenario: REL-019.c Up to date
- **GIVEN** the running version is `1.2.0` and `releases.json` lists `stable` `1.2.0`
- **WHEN** a check runs
- **THEN** it SHALL keep no available version, and the Updates page SHALL say autodo is up to date as of the time of the check

#### Scenario: REL-019.d A failed check is shown, not retried
- **GIVEN** a check found `1.2.0` available earlier
- **WHEN** a later check gets a server error, times out, or receives a `releases.json` without a valid version for the channel
- **THEN** the Updates page SHALL say the last check failed, with its time and reason, the earlier `1.2.0` SHALL stay available, and no further request SHALL be sent until the next start, daily run or Check now

#### Scenario: REL-019.e Check now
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
