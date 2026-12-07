## ADDED Requirements

### Requirement: CON-013 Finding this computer from the container
For a service on the computer that runs the container (a local mail bridge, Ollama, LM Studio), a preset SHALL fill in the first of these candidate hosts that answers on the service's port within three seconds overall: `host.docker.internal`, `host.containers.internal`, the address requests to the web UI arrive from (when it is not the container's own), and `127.0.0.1`. A mail bridge answers with an IMAP greeting, a model runtime with any HTTP response.

#### Scenario: CON-013.a The address the UI is reached from
- **GIVEN** UI requests that arrive from `169.254.73.254`, and a bridge-like test IMAP server that answers only at that address
- **WHEN** a user chooses the `Proton Bridge` preset
- **THEN** the form SHALL hold host `169.254.73.254`

#### Scenario: CON-013.b Model presets for this computer
- **GIVEN** a fake model runtime that answers HTTP on port `11434` only as `host.docker.internal`
- **WHEN** a user chooses the `Ollama on this computer` preset
- **THEN** the base URL SHALL be `http://host.docker.internal:11434/v1`

### Requirement: CON-014 Finding a host service stays local
The checks of CON-013 SHALL skip a candidate whose name resolves outside the WEB-002 ranges (loopback, private, link-local), and SHALL send no login and no credential.

#### Scenario: CON-014.a Only local candidates, no login
- **GIVEN** `host.docker.internal` resolves to `203.0.113.10`, and a test IMAP server answers on `127.0.0.1`
- **WHEN** a user chooses the `Proton Bridge` preset
- **THEN** no connection SHALL be opened to `203.0.113.10`, the form SHALL hold `127.0.0.1`, and the test server SHALL have received no IMAP command

## MODIFIED Requirements

### Requirement: CON-010 Testing a mail connection
The `Test` action of a mail connection SHALL connect, check the certificate (CON-009), log in, list the mailboxes and report: `reachable` with the time taken, the number of messages in `INBOX`, the sent mailbox it found and whether the server offers `MOVE`; or `not reachable`, `login failed` or `certificate changed` with the reason. The last result SHALL be shown on the connections page. A test SHALL change nothing on the server (MIN-001).

#### Scenario: CON-010.a A working connection
- **GIVEN** a test IMAP server with 4 messages in `INBOX`, a mailbox `Sent` with the attribute `\Sent`, and `MOVE` among its capabilities
- **WHEN** a user tests the connection
- **THEN** the page SHALL show `reachable` with the time taken, `4 messages in INBOX`, the sent mailbox `Sent` and `moves supported`

#### Scenario: CON-010.b Nothing listening
- **WHEN** a user tests a connection whose port refuses connections
- **THEN** the page SHALL show `not reachable` and say, in plain words, that the server isn't running or that a mail bridge on this computer isn't running or isn't logged in, and SHALL not link to a runbook

#### Scenario: CON-010.c A wrong password
- **WHEN** a user tests a connection whose server refuses the login
- **THEN** the page SHALL show `login failed` and suggest checking the user name and password

### Requirement: CON-011 Mail connection presets
The form SHALL offer the presets `Proton Bridge`, `Gmail` and `Other IMAP server`. A preset SHALL only fill in fields of the general form, including the mailbox action settings (CON-012), and show help. The `Proton Bridge` preset SHALL find its host as described in CON-013. Every field SHALL stay editable, and a connection SHALL behave the same with or without a preset.

#### Scenario: CON-011.a The Proton Bridge preset
- **GIVEN** a bridge-like test IMAP server answering on `127.0.0.1:1143`, and no other candidate answering
- **WHEN** a user chooses `Proton Bridge`
- **THEN** the form SHALL hold host `127.0.0.1`, port `1143` and `starttls`, its help SHALL say that the password is the one Bridge shows, not the Proton password, and that the certificate is confirmed in one step when the connection is tested, and it SHALL not link to a runbook

#### Scenario: CON-011.b The Gmail preset
- **WHEN** a user chooses `Gmail`
- **THEN** the form SHALL hold host `imap.gmail.com`, port `993` and `tls`, and its help SHALL say to use an app password, which needs 2-Step Verification on the Google account

#### Scenario: CON-011.c A preset only fills in the form
- **GIVEN** a connection added with the `Gmail` preset, whose host a user then changes to `imap.example.com`
- **WHEN** it is tested and swept
- **THEN** it SHALL connect only to `imap.example.com`, and its stored settings SHALL be the same as those of a connection typed in by hand with the same values

#### Scenario: CON-011.d Presets fill in the mailbox action settings
- **WHEN** a user chooses `Proton Bridge`, then `Gmail`, then `Other IMAP server`
- **THEN** the form SHALL hold label mode `label mailboxes`, label prefix `Labels/`, completed folder `\Archive` and folder prefix `Folders/`; then `label mailboxes`, no prefix and `\All`; then port `993`, `tls`, `keywords` and `\Archive`; and `Tidy this mailbox` SHALL stay off each time

#### Scenario: CON-011.e Bridge not answering
- **GIVEN** no candidate answers on port `1143`
- **WHEN** a user chooses `Proton Bridge`
- **THEN** the host field SHALL be empty, and the help SHALL say that Bridge isn't running or isn't logged in on this computer, and to start it and choose the preset again
