## ADDED Requirements

### Requirement: CON-016 A mailbox's web mail
A mail connection SHALL hold the web mail where its mail can be opened: `Proton Mail`, `Gmail` or none. The presets SHALL fill it in: `Proton Mail` for `Proton Bridge`, `Gmail` for `Gmail` and none for `Other IMAP server`. A user SHALL be able to change it in the connection's form. It SHALL only make the app show a link the user can follow (MTR-022); autodo SHALL make no request to the web mail.

#### Scenario: CON-016.a The presets fill it in
- **WHEN** the presets `Proton Bridge`, `Gmail` and `Other IMAP server` are read
- **THEN** their web mail SHALL be `Proton Mail`, `Gmail` and none

#### Scenario: CON-016.b Changing it
- **GIVEN** a mail connection added with the `Other IMAP server` preset
- **WHEN** a user changes its web mail to `Proton Mail`
- **THEN** the connection SHALL keep `Proton Mail`, and the audit log SHALL record the change
