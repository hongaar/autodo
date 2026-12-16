## MODIFIED Requirements

### Requirement: CON-008 Mail connections are added in Connections
A user SHALL be able to add a mail connection in Connections: name, host, port, security (`starttls` or `tls`), user name, password and default area; sweeping Sent is on by default. The host MAY be loopback, a host-gateway name, a LAN host or a public host; it is the connection's declared host (MIN-001). A mail connection SHALL be tied to the instance that created it (CON-004). Changes SHALL be audited without the password, and removal SHALL keep the imported mail.

#### Scenario: CON-008.a Adding a mail connection
- **WHEN** a user adds `home-mail` with host `127.0.0.1`, port `1143`, `starttls`, user `alex@example.com`, a password and default scope `Household`
- **THEN** Connections SHALL list it as a mailbox, it SHALL be tied to this instance, and the audit log SHALL record the addition without the password

#### Scenario: CON-008.b Invalid mail connections are refused
- **WHEN** a user submits a mail connection whose host is empty or holds a scheme or path such as `imaps://imap.example.com/`, whose port is `0` or `70000`, with an empty user name, without a password, or with a duplicate name
- **THEN** it SHALL be refused and nothing SHALL be stored

#### Scenario: CON-008.c Removing keeps the mail
- **GIVEN** a mail connection with 3 imported mails
- **WHEN** a user removes it
- **THEN** `mail-sweep` SHALL no longer sweep it, and the 3 mails SHALL be kept

#### Scenario: CON-008.d Sent is swept by default
- **GIVEN** a test IMAP server with a mailbox `Sent` with the attribute `\Sent`
- **WHEN** a user adds a mail connection to it without touching the Sent choice, and `mail-sweep` runs
- **THEN** the connection SHALL sweep `INBOX` and `Sent`
