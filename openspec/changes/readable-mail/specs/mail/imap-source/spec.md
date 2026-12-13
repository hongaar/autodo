## ADDED Requirements

### Requirement: MIN-014 A mail, for reading
A mail SHALL also be given for reading: blocks, each a heading, a paragraph, a list item, a quote or a label with its value, built from its HTML part when there is one, else from its text part. A link SHALL be kept as its own words with its address; a bare address SHALL become a link named by its site. A table SHALL be read row by row, and a row of two short cells SHALL become a label with its value. Nothing of it SHALL be rendered as HTML, and no remote resource SHALL be loaded.

#### Scenario: MIN-014.a Headings, lists and named links
- **GIVEN** a mail whose HTML part holds a heading `Your parcel was dispatched`, a paragraph with the link `track your parcel` to `https://shop.example.com/track?id=1`, a list of two items, a script and an image from `https://tracker.example.com/p.gif`
- **WHEN** it is given for reading
- **THEN** it SHALL hold the heading, the paragraph with the link `track your parcel` and its address, and two list items, and nothing of the script, the image or `tracker.example.com`

#### Scenario: MIN-014.b Two cells become a label and its value
- **GIVEN** a mail whose HTML part holds a table with the rows `Order | 4031-7720` and `Arriving | Tuesday 15 December`
- **WHEN** it is given for reading
- **THEN** it SHALL hold the label `Order` with the value `4031-7720`, and the label `Arriving` with the value `Tuesday 15 December`

#### Scenario: MIN-014.c Addresses in a text part
- **GIVEN** a mail with only a text part holding `Your orders (https://shop.example.com/orders?ref=abc)` and the bare address `https://help.example.com/contact`
- **WHEN** it is given for reading
- **THEN** it SHALL hold the link `Your orders` to the first address, and the link `help.example.com` to the second, and the addresses SHALL NOT be written out as text

### Requirement: MIN-015 Clutter is left out of a mail for reading
Images, scripts, styles, forms, hidden text, spacer characters, empty blocks and a first block that only repeats the subject SHALL be left out of a mail for reading. Only an `http`, `https` or `mailto` address SHALL be kept as a link; other links SHALL keep only their words.

#### Scenario: MIN-015.a Clutter is dropped
- **GIVEN** a mail with the subject `Your parcel is on its way` whose HTML part starts with a hidden preview text, a paragraph `Your parcel is on its way`, zero-width spacers and three empty paragraphs
- **WHEN** it is given for reading
- **THEN** its first block SHALL be the first one that says something else, and no block SHALL be empty

#### Scenario: MIN-015.b Only web and mail links
- **GIVEN** a mail whose HTML part holds a link `click here` to `javascript:alert(1)`
- **WHEN** it is given for reading
- **THEN** `click here` SHALL be kept as plain words, without a link
