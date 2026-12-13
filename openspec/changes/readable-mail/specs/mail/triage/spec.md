## MODIFIED Requirements

### Requirement: MTR-022 A mail, opened
The Mail API SHALL return for one mail: sender, date, subject, area, the gist when there is one, the card on Today if any, its text for reading (MIN-014, never as HTML), its attachments each with the paper it was filed as (MTR-011) if any, and where it was put and why: its scope, the labels and folder the mailbox tools applied, and the triage reason. It SHALL give a reply address and subject that start a reply in the user's own mail app.

#### Scenario: MTR-022.a Opened with a card and a paper
- **GIVEN** the `action` mail `Renewal 2027` from `info@example.com` with an open todo and the attachment `Renewal-2027.pdf` filed as a paper
- **WHEN** a user opens it
- **THEN** the answer SHALL hold the gist, the card, the text for reading, the attachment with a link to its paper, the scope, the labels, the triage reason, and the reply address `info@example.com` with the subject `Re: Renewal 2027`

#### Scenario: MTR-022.b No gist, no gist line
- **GIVEN** a mail `Your bill for November` that was triaged without a gist
- **WHEN** a user opens it
- **THEN** the answer SHALL hold no gist

## ADDED Requirements

### Requirement: MTR-026 Opening a mail at its web mail
When a mail's connection names its web mail (CON-016), the Mail API SHALL give the name of that web mail and the address that opens the mail there: for `Proton Mail` from the mail's Proton id, for `Gmail` from its Message-ID and the connection's user. Without a web mail, or without the id it needs, it SHALL give none.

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

### Requirement: MTR-027 An opened mail reads well
An opened mail SHALL show its text for reading as headings, paragraphs, lists and labels with their values. A link SHALL show its own words with an outbound mark, name its site when pointed at, and open in a new tab without telling the site where it came from. It SHALL show `In short` only when the mail has a gist, and `Open in <web mail>` when the API gives that address. Nothing in it SHALL scroll sideways.

#### Scenario: MTR-027.a A shop's mail, readable
- **GIVEN** the synthetic world and a shop's mail `Your parcel is on its way` with no gist, long tracking links and labels with values, from a `Proton Mail` connection
- **WHEN** a user opens it at 390×844 and at 1280×800
- **THEN** it SHALL show no `In short`, the links by their own words, the labels with their values and `Open in Proton Mail`, and the opened mail SHALL NOT scroll sideways
