## REMOVED Requirements

### Requirement: CON-016 A mailbox's web mail
**Reason**: A mailbox's web mail is no longer a setting a user changes; it follows from the mailbox's preset.
**Migration**: CON-022 holds the web mail a preset gives.

## ADDED Requirements

### Requirement: CON-022 A mailbox's web mail comes from its preset
A mail connection SHALL hold the web mail its preset gives it: `Proton Mail` for `Proton Bridge`, `Gmail` for `Gmail` and none for `Other IMAP server`. It SHALL NOT be a setting: changing a connection SHALL keep it. It SHALL only make the app show a link the user can follow (MTR-026); autodo SHALL make no request to the web mail.

#### Scenario: CON-022.a The presets fill it in
- **WHEN** mailboxes are added with the presets `Proton Bridge`, `Gmail` and `Other IMAP server`
- **THEN** their web mail SHALL be `Proton Mail`, `Gmail` and none

#### Scenario: CON-022.b Changing a mailbox keeps it
- **GIVEN** a mailbox added with the `Proton Bridge` preset
- **WHEN** a user changes its sign-in
- **THEN** its web mail SHALL still be `Proton Mail`, and neither its sheet nor the API SHALL offer a way to change it
