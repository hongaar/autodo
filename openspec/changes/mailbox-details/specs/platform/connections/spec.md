## MODIFIED Requirements

### Requirement: CON-016 A mailbox's web mail
A mail connection SHALL hold its web mail (`Proton Mail`, `Gmail` or none), filled in by its preset, and whether its mail links there, on by default. A user SHALL be able to turn the links off and on, audited. With the links off, or no web mail, a mail SHALL name no web mail (MTR-026). autodo SHALL make no request to the web mail.

#### Scenario: CON-016.a The presets fill it in
- **WHEN** the presets `Proton Bridge`, `Gmail` and `Other IMAP server` are read
- **THEN** their web mail SHALL be `Proton Mail`, `Gmail` and none

#### Scenario: CON-016.b Changing it
- **GIVEN** a mail connection added with the `Proton Bridge` preset, and a mail of it with a Proton id
- **WHEN** a user turns its links to `Proton Mail` off
- **THEN** the mail SHALL name no web mail, the connection SHALL keep `Proton Mail` as its web mail, and the audit log SHALL record the change
- **AND WHEN** the user turns them on again
- **THEN** the mail SHALL name `Proton Mail` with the address that opens it there
