## RENAMED Requirements
- FROM: `### Requirement: LNG-008 One voice in the new frontend`
- TO: `### Requirement: LNG-008 One voice in the app`

## MODIFIED Requirements

### Requirement: LNG-008 One voice in the app
Every text of the app SHALL come from a flat JSON catalogue, `texts/en.json` and `texts/nl.json` per folder under `frontend/src`, both with the same keys and placeholders. The gate SHALL check every catalogue and fail, naming the file and key, for a text that breaks the voice (autodo is "I", the person "you", in both languages): a label that calls the person "me" or "my", autodo in the third person, an exclamation mark or an emoji, or a key or catalogue missing in one language.

#### Scenario: LNG-008.a A label in the person's voice is refused
- **GIVEN** a catalogue with the labels `Ask me first`, `Open my mail app`, `I always ask first` and `How much I do on my own`, the sentence `Tell me when it is done.`, and the person's own reply `This isn't for me` under the key `reply.not_for_me`
- **WHEN** the check runs
- **THEN** it SHALL fail for the first two keys, naming the file and the key, and SHALL NOT fail for the other four

#### Scenario: LNG-008.b Third person and shouting are refused
- **GIVEN** a catalogue with the texts `The assistant filed it.`, `autodo asks first`, `Asks first`, `Done!` and a text with an emoji
- **WHEN** the check runs
- **THEN** it SHALL fail for each of the five keys

#### Scenario: LNG-008.c The frontend's own catalogues pass
- **WHEN** the check runs on the repository
- **THEN** it SHALL find the shared catalogue `frontend/src/texts/en.json` and report no problem in any catalogue

#### Scenario: LNG-008.d Dutch keys follow English keys
- **GIVEN** a folder whose `nl.json` has a key that its `en.json` lacks, and a file that is not a flat map of strings
- **WHEN** the check runs
- **THEN** it SHALL fail for the key and for the file

#### Scenario: LNG-008.e Both languages are complete
- **GIVEN** a folder whose `nl.json` lacks a key of its `en.json` and has another key with an empty text, a folder whose Dutch text names a placeholder its English text lacks, a folder with only `en.json` and a folder with only `nl.json`
- **WHEN** the check runs
- **THEN** it SHALL fail for the two keys, for the placeholder and for each of the two lone files

#### Scenario: LNG-008.f A Dutch label in the person's voice is refused
- **GIVEN** the Dutch labels `Vraag het mij eerst` and `Hoeveel ik zelf doe met mijn tijd`
- **WHEN** the check runs
- **THEN** it SHALL fail for the first and SHALL NOT fail for the second, where autodo speaks as "ik"

### Requirement: LNG-001 One language per instance
Each instance SHALL have one language, `Nederlands` (`nl`) or `English` (`en`), the setting `you.language`. The
login screen, every screen behind it and the recovery sheet SHALL be in it, with a matching `lang` attribute on
the entry page. Setting up, before its language question, SHALL follow the browser's `Accept-Language`: Dutch
when it prefers `nl`, otherwise English.

#### Scenario: LNG-001.a Existing instances stay English
- **GIVEN** settings with no `you.language`
- **WHEN** a user logs in and opens Today
- **THEN** the app SHALL be in English with `lang="en"`, and Settings SHALL show `English` as the language

#### Scenario: LNG-001.b A Dutch instance is Dutch everywhere
- **GIVEN** an instance whose language is `Nederlands`
- **WHEN** a user opens the login screen, logs in, and opens Today and Papers
- **THEN** the entry page SHALL have `lang="nl"`, the login button SHALL read `Inloggen`, and the places SHALL
  read `Vandaag` and `Papieren`

#### Scenario: LNG-001.c The wizard follows the browser until a language is chosen
- **GIVEN** a fresh container
- **WHEN** a browser that prefers `nl-NL` opens `/setup`, and another that prefers `en-GB` does the same
- **THEN** the first SHALL see the token step in Dutch and the second in English

### Requirement: LNG-002 Every visible text is translated
Every text the app shows SHALL come from its text catalogue (UIX-020), where each key has an English and a Dutch text and the Dutch texts follow the Dutch glossary of the UI guide. User data and typed input SHALL be shown as they are. Dates, times, numbers and amounts SHALL be formatted for the language, in Dutch as `8 december 2026`, `14:05`, `0,80` and `€ 1.234,56`.

#### Scenario: LNG-002.a Every text comes from the table
- **WHEN** the gate checks the app's text catalogue and the screens that use it
- **THEN** it SHALL fail, naming the file and line, for any key a screen names that no catalogue has, and, naming the file and key, for any key without both an English and a Dutch text

#### Scenario: LNG-002.b No English on a Dutch page
- **GIVEN** a Dutch instance with the synthetic world
- **WHEN** every screen of the app is opened
- **THEN** no visible text outside user data and what autodo wrote itself SHALL equal the English text of a catalogue key whose Dutch text differs

#### Scenario: LNG-002.c Dutch formats
- **GIVEN** a Dutch instance with a payment of `-123456` minor units in `EUR` on 2026-12-08
- **WHEN** a user opens the payment in Money
- **THEN** the amount SHALL read `€ -1.234,56` and the date `8 december 2026`

#### Scenario: LNG-002.d Messages after an action are translated
- **GIVEN** a Dutch instance
- **WHEN** a user saves an empty name for the computer in Settings
- **THEN** the screen SHALL name the problem in Dutch and nothing SHALL change

### Requirement: LNG-006 Design rules and accessibility hold in Dutch
The accessibility check of the app (UIX-023.c) SHALL hold in both languages, and longer Dutch words SHALL NOT
overflow controls or push a screen wider than the viewport.

#### Scenario: LNG-006.a Accessibility in Dutch
- **WHEN** the accessibility check of UIX-023.c runs on every screen on a Dutch instance, in the light theme and
  the night shift
- **THEN** it SHALL report no violation of impact `serious` or `critical`, and no screen SHALL scroll sideways
  at 390px wide

#### Scenario: LNG-006.b Design rules in Dutch
- **WHEN** every screen of the app is opened on a Dutch instance, at 1280px and at 390px wide
- **THEN** no control's text SHALL overflow it, and no screen SHALL scroll sideways

## REMOVED Requirements

### Requirement: LNG-005 Quick jump knows both names
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Find or ask (SRH-017) replaces quick jump.

### Requirement: LNG-007 Decimal fields take the instance format
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: The API takes amounts as integer minor units (API-003); the app reads what a person types.

