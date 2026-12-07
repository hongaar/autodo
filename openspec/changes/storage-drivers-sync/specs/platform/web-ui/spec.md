## MODIFIED Requirements

### Requirement: UIX-002 Few, plain destinations
The sidebar SHALL list, in order: Home, `Waiting for you`, a `Your things` group (one entry per module enabled in any scope, then `People and things`), an `Areas` group with the top-level scopes, then `Assistant` and `Settings`. Every other page SHALL be reached through the Assistant page (UIX-015) or Settings, which groups its pages under `You`, `People`, `Connections`, `Safety` and `This computer`. Every existing URL SHALL keep working, and nested pages SHALL show a breadcrumb.

#### Scenario: UIX-002.a Every page within two clicks
- **WHEN** a logged-in user starts on the home page
- **THEN** every page of the inventory SHALL be reachable in at most two clicks, except the page of one record (such as an AI model), which SHALL be one click from its list, and every URL that existed before this change SHALL answer with a page that shows the same settings, actions and information it showed before

#### Scenario: UIX-002.b Settings are grouped
- **WHEN** a user opens Settings
- **THEN** the page SHALL show the five group headings `You`, `People`, `Connections`, `Safety` and `This computer`, and `Your account`, `Who can log in`, `AI models`, `Mailboxes`, `Cloud storage`, `Activity`, `Name and home network`, `Security certificate` and `System status` SHALL each open their page, and no other page SHALL be listed

#### Scenario: UIX-002.c Scopes in the sidebar
- **GIVEN** top-level scopes `Household` and `Example BV`, and `Garden` inside `Household`
- **WHEN** a user opens any page
- **THEN** the sidebar SHALL list `Household` and `Example BV` under `Areas`, each linking to its area page, SHALL NOT list `Garden`, and SHALL NOT have an entry `Conversations`

### Requirement: UIX-014 Getting started on Home
Until an AI model, a scope and cloud storage exist, Home SHALL show a `Getting started` list as its first section, with one step each for those three and, when the mail module is installed, one for connecting a mailbox. Each step SHALL say whether it is done, in a word and an icon, and an open step SHALL link to the page where it is done. The list SHALL be computed from what exists and SHALL NOT store anything; it SHALL NOT replace or hide the warnings of `Needs attention`.

#### Scenario: UIX-014.a A fresh instance
- **GIVEN** a claimed instance with one model connection, no scope, no cloud storage and the mail module installed
- **WHEN** a user opens Home
- **THEN** `Getting started` SHALL come first and show the AI model step as done and the area, cloud storage and mailbox steps as open, each linking to its page, and `Needs attention` SHALL still show the warning of STO-005.b

#### Scenario: UIX-014.b Gone once set up
- **GIVEN** a model connection, a scope and connected cloud storage, and no mailbox
- **WHEN** a user opens Home
- **THEN** Home SHALL NOT show `Getting started`
