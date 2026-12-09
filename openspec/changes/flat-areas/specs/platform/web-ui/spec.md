## ADDED Requirements

### Requirement: UIX-030 Empty states show the next step
A list or page that has nothing to show yet SHALL say in one sentence what will appear there and why it matters, and SHALL offer the first step as a button when the user can take it on that page.

#### Scenario: UIX-030.a No AI model yet
- **GIVEN** an instance without model connections
- **WHEN** a user opens the AI models page
- **THEN** the page SHALL say that the assistant needs an AI model before it can do anything, and offer a button `Add your first AI model`

## MODIFIED Requirements

### Requirement: UIX-002 Few, plain destinations
The sidebar SHALL list, in order: Home, `Waiting for you`, a `Your things` group (one entry per module enabled in any scope, then `People and things`), an `Areas` group with every area, then `Assistant` and `Settings`. Every other page SHALL be reached through the Assistant page (UIX-015) or Settings, which groups its pages under `You`, `People`, `Connections`, `Safety` and `This computer`. Other URLs SHALL keep working (UIX-019), and nested pages SHALL show a breadcrumb.

#### Scenario: UIX-002.a Every page within two clicks
- **WHEN** a logged-in user starts on the home page
- **THEN** every page of the inventory SHALL be reachable in at most two clicks, except the page of one record (such as an AI model), which SHALL be one click from its list, and every URL that existed before this change, with `/scopes` read as `/areas`, SHALL answer with a page that shows the same settings, actions and information it showed before

#### Scenario: UIX-002.b Settings are grouped
- **WHEN** a user opens Settings
- **THEN** the page SHALL show the five group headings `You`, `People`, `Connections`, `Safety` and `This computer`, and `Your account`, `Who can log in`, `AI models`, `Mailboxes`, `Cloud storage`, `Activity`, `Name and home network`, `Security certificate` and `System status` SHALL each open their page, and no other page SHALL be listed

#### Scenario: UIX-002.c Scopes in the sidebar
- **GIVEN** the areas `Household`, `Example BV` and `Garden`
- **WHEN** a user opens any page
- **THEN** the sidebar SHALL list all three under `Areas`, each linking to its area page, and SHALL NOT have an entry `Conversations`

### Requirement: UIX-014 Getting started on Home
Until an AI model and cloud storage exist, Home SHALL show a `Getting started` list as its first section, with one step each for those two and, when the mail module is installed, one for connecting a mailbox. Each step SHALL say whether it is done, in a word and an icon, and an open step SHALL link to the page where it is done. The list SHALL be computed from what exists and SHALL NOT store anything; it SHALL NOT replace or hide the warnings of `Needs attention`.

#### Scenario: UIX-014.a A fresh instance
- **GIVEN** a claimed instance with one model connection, no cloud storage and the mail module installed
- **WHEN** a user opens Home
- **THEN** `Getting started` SHALL come first and show the AI model step as done and the cloud storage and mailbox steps as open, each linking to its page, and `Needs attention` SHALL still show the warning of STO-005.b

#### Scenario: UIX-014.b Gone once set up
- **GIVEN** a model connection and connected cloud storage, and no mailbox
- **WHEN** a user opens Home
- **THEN** Home SHALL NOT show `Getting started`

### Requirement: UIX-015 The Assistant page
An `Assistant` page SHALL say in plain words, with a picture that also has a text equivalent, how the assistant works: it reads the user's things, asks first or acts within what each area allows, and can be undone. It SHALL then show, in this order, `What it did`, `Sent to AI services`, `What it may do`, `What it knows`, `Which AI it uses` and `Conversations`, each with one line on its current state where the data is already computed by the page it links to, and links to the pages of UIX-002.

#### Scenario: UIX-015.a The logs come first
- **GIVEN** the areas `Household` and `Example BV`
- **WHEN** a user opens the Assistant page
- **THEN** the first two sections SHALL link to What the assistant did and Sent to AI services, `What it may do` SHALL link to the settings of `Household` and of `Example BV`, to Every kind of action and to How it earns trust, `What it knows` SHALL link to What it knows of both areas and to Kinds of facts and links, `Which AI it uses` SHALL link to Privacy and cost, AI models and How well each model does, and `Conversations` SHALL come last

#### Scenario: UIX-015.b Conversations from the Assistant page
- **GIVEN** a user with one conversation
- **WHEN** the user opens the Assistant page
- **THEN** its last section `Conversations` SHALL say the user has 1 conversation and link to the Conversations page, and the sidebar SHALL still have no entry `Conversations` (UIX-002.c)

### Requirement: UIX-019 Areas live under /areas
An area's pages SHALL be under `/areas`, the name users see for a scope. The former `/scopes` URLs SHALL NOT answer and SHALL NOT redirect, and no page SHALL link to them.

#### Scenario: UIX-019.a From the sidebar to an area's settings
- **GIVEN** the area `Household`
- **WHEN** a user follows `Household` in the sidebar, then its Settings tab
- **THEN** the browser SHALL show `/areas/<id>` and then `/areas/<id>/settings`, no page of the inventory SHALL link to a URL starting with `/scopes`, and `/scopes` and `/scopes/<id>` SHALL answer 404

## REMOVED Requirements

### Requirement: UIX-008 Empty states show the next step
**Reason**: areas are a flat list (change `flat-areas`); its inherited behaviour has no place.
**Migration**: replaced by UIX-030. Existing data is not carried over: before v1.0.0, an instance is installed fresh.
