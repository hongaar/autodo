## ADDED Requirements

### Requirement: SRH-013 Find, in four groups
The Find API SHALL search (SRH-003, SRH-008) every area the user can see, or the areas in view when given, and return the matches in four groups in this order: people and things (subjects), mail, papers and money (transactions), at most 3 each, with the number of further matches per group. Each match SHALL carry its title, area, one short line and what it links to. Other kinds SHALL NOT be returned here.

#### Scenario: SRH-013.a A word finds in every group
- **GIVEN** the subject `Eneco`, 4 mails, 3 papers and 2 transactions that match `eneco`, in `Household`
- **WHEN** a user finds `eneco` with all areas in view
- **THEN** the answer SHALL hold `Eneco` under people and things, 3 mails with 1 more, 3 papers and 2 transactions, in that group order

#### Scenario: SRH-013.b Every area by default
- **GIVEN** a paper matching `vos` in `Business` and a mail matching `vos` in `Household`
- **WHEN** a user finds `vos` without naming an area
- **THEN** both SHALL be found, each with its area

### Requirement: SRH-014 Find in one place
The Find API SHALL take a place (`mail`, `papers` or `money`) and then return only that group, at most 20 matches. The find field on Mail, Papers and Money SHALL search in that place, and SHALL still offer to ask (CHT-017).

#### Scenario: SRH-014.a Only mail
- **GIVEN** the matches of SRH-013.a
- **WHEN** a user finds `eneco` in `mail`
- **THEN** the answer SHALL hold the 4 mails and nothing else

### Requirement: SRH-015 What I know about a person or thing
A subject found SHALL unfold in place what autodo knows about it: its kind and area, its facts that are not sensitive, and how many mails, papers and payments are linked to it. A sensitive fact SHALL be shown only as marked sensitive with its value hidden until the user asks for it (SRH-007).

#### Scenario: SRH-015.a What I know
- **GIVEN** the subject `Eneco` with the fact `customer number` `55 20 183`, a sensitive fact, 11 linked papers and 14 linked mails
- **WHEN** a user unfolds `Eneco` in Find
- **THEN** it SHALL show the kind, the area, the customer number, the sensitive fact marked with its value hidden, and the counts 11 papers and 14 mails

### Requirement: SRH-016 A match opens in place
A mail, paper or payment found SHALL open in place with its short version (the mail's gist, MTR-020; the paper's facts; the payment's amount and state, LED-018) and a link to open it in Mail, Papers or Money.

#### Scenario: SRH-016.a Opened in place
- **GIVEN** the paper `Eneco, bill for November` found by `eneco`
- **WHEN** a user opens it from Find
- **THEN** its amount, date and folder SHALL be shown in place with a link that opens it in Papers

### Requirement: SRH-017 The Find screen
The new frontend SHALL have one find field, under the bar on the phone and on top of the page on a wide screen; focusing it SHALL open Find. Typing SHALL show the groups as they come; two or more words SHALL also offer `Ask me this as a question` with a yellow Ask. With nothing typed, Find SHALL show a few things to try and the questions asked before (CHT-019). Search, quick jump and chat SHALL have no other entry in the new frontend.

#### Scenario: SRH-017.a From a word to a question
- **GIVEN** the synthetic world and a fake model for `chat.respond`
- **WHEN** a user focuses the find field, types `eneco`, then `energy this year`, and presses Ask
- **THEN** the groups SHALL show for `eneco` with no offer to ask, the offer SHALL show for `energy this year`, and the answer SHALL show in prose with its sources
