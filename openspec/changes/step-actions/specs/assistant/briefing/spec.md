## ADDED Requirements

### Requirement: BRF-026 Buttons on a step
An opened card SHALL show each step's actions (TDO-013) as buttons under its words: `Open` with the site, `Copy` with the value, `Call` with the number, `Write to` with the address and `Open` with the paper's name. A site SHALL open in a new tab without telling it where the person came from. When a link's site is not the site of the sender's address, a line under the button SHALL say which site the mail came from. The card's own link and copyable details (BRF-012) SHALL be left out where a step already offers the same. Nothing SHALL be opened, called or sent without a press.

#### Scenario: BRF-026.a Open and copy
- **GIVEN** an open todo with a step that opens `https://portal.example.com/a` and a step that copies `48-2210`
- **WHEN** a user opens its card
- **THEN** the first step SHALL have the link `Open portal.example.com` to that address in a new tab, and the second a button `Copy 48-2210` that copies it and then says `Copied`

#### Scenario: BRF-026.b Another site than the sender's
- **GIVEN** a mail from `info@club.example.com` and its todo with a step that opens `https://stem.example.net/v`
- **WHEN** a user opens its card
- **THEN** the step SHALL have the link `Open stem.example.net` and the line `The mail came from club.example.com.`

#### Scenario: BRF-026.c Not shown twice
- **GIVEN** a todo with the link `https://portal.example.com/a`, the copyable detail `Code 48-2210`, and steps that offer both
- **WHEN** a user opens its card
- **THEN** the link and `48-2210` SHALL each be offered once, on their step
