## MODIFIED Requirements

### Requirement: MTR-026 Opening a mail at its web mail
When a mail's connection has a web mail (CON-022), the Mail API SHALL give the name of that web mail and the address that opens the mail there: for `Proton Mail` from the mail's Proton id, for `Gmail` from its Message-ID and the connection's user. Without a web mail, or without the id it needs, it SHALL give none.

#### Scenario: MTR-026.a Opened in Proton Mail
- **GIVEN** a mail with the header `X-Pm-Internal-Id: m1-proton==` from a connection whose web mail is `Proton Mail`
- **WHEN** a user opens it
- **THEN** the answer SHALL name `Proton Mail` with the address `https://mail.proton.me/u/0/all-mail/m1-proton%3D%3D`

#### Scenario: MTR-026.b Opened in Gmail
- **GIVEN** a mail with the Message-ID `<m1@example.com>` from a connection with user `alex@example.com` whose web mail is `Gmail`
- **WHEN** a user opens it
- **THEN** the answer SHALL name `Gmail` with the address `https://mail.google.com/mail/?authuser=alex%40example.com#search/rfc822msgid%3Am1%40example.com`

#### Scenario: MTR-026.c No web mail, no address
- **GIVEN** a mail from a connection without a web mail, and a mail from a `Proton Mail` connection without `X-Pm-Internal-Id`
- **WHEN** a user opens each
- **THEN** neither answer SHALL hold a web mail address
