# platform/language Specification

## Purpose

Gives each instance one language, Nederlands or English, that the web UI and the assistant both follow: every visible text comes from one table with an English and a Dutch text, dates and amounts use the language's format, and workloads that write for people are told the language. Eval sets cover Dutch so models are scored on Dutch mail too.

## Requirements

### Requirement: LNG-001 One language per instance
Each instance SHALL have one language, `Nederlands` (`nl`) or `English` (`en`), stored in its settings in `/state`; settings without one SHALL mean English. The login page, every page behind it and the recovery sheet SHALL be served in it, with a matching `lang` attribute. Pages before the wizard's language choice SHALL follow the browser's `Accept-Language`: Dutch when it prefers `nl`, otherwise English.

#### Scenario: LNG-001.a Existing instances stay English
- **GIVEN** instance settings written before this change, with no language
- **WHEN** a user logs in and opens Home
- **THEN** the page SHALL be in English with `lang="en"`, and the settings page SHALL show `English` as the language

#### Scenario: LNG-001.b A Dutch instance is Dutch everywhere
- **GIVEN** an instance whose language is `Nederlands`
- **WHEN** a user opens the login page, logs in, and opens Home, Todos and Settings
- **THEN** every page SHALL have `lang="nl"`, the login button SHALL read `Inloggen`, and the sidebar SHALL read `Overzicht`, `Taken` and `Instellingen`

#### Scenario: LNG-001.c The wizard follows the browser until a language is chosen
- **GIVEN** a fresh container
- **WHEN** a browser that prefers `nl-NL` opens the setup token page, and another that prefers `en-GB` does the same
- **THEN** the first SHALL see the page in Dutch and the second in English

### Requirement: LNG-002 Every visible text is translated
Every text the web UI shows SHALL come from one text table, where each key has an English and a Dutch text and the Dutch texts follow the Dutch glossary of the UI guide: template text, labels, help texts, messages, the briefing and the names of tools and AI tasks. Technical details (UIX-003), user data and typed input SHALL be shown as they are. Dates, times, numbers and amounts SHALL be formatted for the language, in Dutch as `8 december 2026`, `14:05`, `0,80` and `€ 1.234,56`.

#### Scenario: LNG-002.a Every text comes from the table
- **WHEN** the gate checks every template and the web adapter's code
- **THEN** it SHALL fail, naming the file and line, for any visible template text written in place instead of taken from the table, for any key used that the table lacks, for any key without both an English and a Dutch text, and for any key nothing uses

#### Scenario: LNG-002.b No English on a Dutch page
- **GIVEN** a Dutch instance with synthetic data in every module
- **WHEN** every page of the inventory is opened, with every disclosure except Technical details expanded
- **THEN** no visible text outside user data and Technical details SHALL equal the English text of a table key whose Dutch text differs

#### Scenario: LNG-002.c Dutch formats
- **GIVEN** a Dutch instance with a ledger transaction of `-123456` minor units in `EUR` on 2026-12-08 and an eval accuracy of `0.80`
- **WHEN** a user opens the transaction and the scoreboard
- **THEN** the amount SHALL read `€ -1.234,56`, the date `8 december 2026` and the accuracy `0,80`

#### Scenario: LNG-002.d Messages after an action are translated
- **GIVEN** a Dutch instance
- **WHEN** a user submits an empty instance name on the `Name and home network` page
- **THEN** the page SHALL name the problem in Dutch and nothing SHALL change

### Requirement: LNG-003 The assistant writes in the instance language
A workload that writes text for people (such as `chat.respond`, `mail.triage`, `mail.extract_actions`, `memory.update`) SHALL get one fixed sentence naming the instance language in its instructions, and SHALL write its reply, reasons, todo titles, facts and rules in it. Other workloads SHALL NOT get the sentence. It SHALL pass through redaction and the egress log like the rest of the instructions. Stored texts SHALL NOT be rewritten when the language changes.

#### Scenario: LNG-003.a The language travels with the request
- **GIVEN** a Dutch instance and a fake model connection
- **WHEN** a user sends a chat message, and a synthetic mail is triaged
- **THEN** the instructions of both requests SHALL contain the Dutch-language sentence, the `redact.entities` request SHALL NOT, and the egress log SHALL record the calls as before

#### Scenario: LNG-003.b A language change keeps stored texts
- **GIVEN** a Dutch instance with a todo `Factuur betalen` created from mail and a chat reply in Dutch
- **WHEN** a user switches the instance to English and a new mail is triaged
- **THEN** the old todo and chat reply SHALL be unchanged, and the new request SHALL carry the English-language sentence

### Requirement: LNG-004 Eval sets cover Dutch
The eval sets of `mail.triage`, `mail.extract_actions`, `chat.respond` and `redact.entities` SHALL each include synthetic Dutch cases, marked with their language. An eval case SHALL be run with the language sentence of its own language (LNG-003). The scoreboard SHALL show the accuracy per language for a workload whose eval set has cases in both.

#### Scenario: LNG-004.a Dutch cases exist
- **WHEN** the test suite loads the packaged eval sets
- **THEN** each of `mail.triage`, `mail.extract_actions`, `chat.respond` and `redact.entities` SHALL have at least three cases marked `nl` and three marked `en`, and every value in them SHALL pass the synthetic-fixture lint

#### Scenario: LNG-004.b Accuracy per language
- **GIVEN** a fake model that answers every English `mail.triage` case correctly and one of three Dutch cases
- **WHEN** a user runs its evals
- **THEN** the scoreboard SHALL show `mail.triage` with its overall accuracy and, per language, `English 1.00` and `Nederlands 0.33`

#### Scenario: LNG-004.c Eval runs respect the mode in every language
- **GIVEN** a cloud model
- **WHEN** a user runs its evals
- **THEN** neither the English nor the Dutch `redact.entities` cases SHALL be sent to it

### Requirement: LNG-005 Quick jump knows both names
Quick jump (UIX-011) SHALL find each page, area and setting by its name in the instance language, and also by its English name and its glossary synonyms.

#### Scenario: LNG-005.a Jumping in Dutch
- **GIVEN** a Dutch instance
- **WHEN** a user presses `Ctrl+K`, types `donker`, and presses Enter, and later types `dark` and presses Enter
- **THEN** both times the browser SHALL open `Je account` with the theme setting in view

### Requirement: LNG-006 Design rules and accessibility hold in Dutch
The design rules (UIX-013) and the accessibility check (UIX-010) SHALL hold in both languages, so longer Dutch words SHALL NOT overflow controls or push the page wider than the viewport.

#### Scenario: LNG-006.a Accessibility in Dutch
- **WHEN** the accessibility check of UIX-010 runs on every page of the inventory on a Dutch instance, in the light and the dark theme
- **THEN** it SHALL report no violation of impact `serious` or `critical`

#### Scenario: LNG-006.b Design rules in Dutch
- **WHEN** the design-rule checks of UIX-013 run on every page of the inventory on a Dutch instance, at 1280px and at 390px wide
- **THEN** every check SHALL pass, no control's text SHALL overflow it, and no page SHALL scroll sideways

### Requirement: LNG-007 Decimal fields take the instance format
On a Dutch instance, every field where a user types an amount, a price or a share SHALL accept a decimal comma with dots between thousands, and also a decimal point. Without a comma, a single dot SHALL be a decimal point. Other text SHALL be refused, not guessed. A field showing a stored value SHALL show it in the instance format. English instances SHALL stay as they are.

#### Scenario: LNG-007.a Dutch amounts are read
- **GIVEN** a Dutch instance with a net worth asset in `EUR` and an AI connection
- **WHEN** a user records the value `1.234,56`, later the value `1234.56`, and sets the connection's input price to `0,15`
- **THEN** the values SHALL be stored as `123456` and `123456` minor units, and the price as `150000` micro-units

#### Scenario: LNG-007.b Fields show the instance format
- **GIVEN** a Dutch instance with an invoice whose VAT line has a net of `123450` minor units at `21%`, and an AI connection with an input price of `0.15`
- **WHEN** a user opens the invoice's VAT lines and the connection's edit page
- **THEN** the net field SHALL hold `1.234,50` and the price field `0,15`, and saving them unchanged SHALL keep the same values

#### Scenario: LNG-007.c Ambiguous text is refused
- **GIVEN** a Dutch instance with a net worth asset in `EUR`
- **WHEN** a user records the value `1.234`, and then the value `1,234.56`
- **THEN** both SHALL be refused with a message in Dutch and nothing SHALL be recorded, and on an English instance the value `1234,56` SHALL be refused as before

### Requirement: LNG-008 One voice in the new frontend
Every text of the new frontend SHALL come from a flat JSON catalogue, `texts/en.json` and `texts/nl.json` per folder under `frontend/src`, both with the same keys and placeholders. The gate SHALL check every catalogue and fail, naming the file and key, for a text that breaks the voice (autodo is "I", the person "you", in both languages): a label that calls the person "me" or "my", autodo in the third person, an exclamation mark or an emoji, or a key or catalogue missing in one language.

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

### Requirement: LNG-009 No machine words on the daily screens
The texts of every catalogue outside the Back office (the screen folders `office` and `settings`) SHALL NOT contain the words proposal, autonomy, model, task, scope, workload, redaction or token, in English or Dutch, singular or plural, and SHALL NOT use the vague amounts "some", "a few" or "soon": the daily screens give exact numbers, dates and names. The word scope SHALL NOT appear in any catalogue (UIX-020).

#### Scenario: LNG-009.a A machine word on Mail, the same word in the Back office
- **GIVEN** the text `I made a proposal.` in the Mail screen's catalogue and `Which AI model I use.` in the Back office's catalogue
- **WHEN** the check runs
- **THEN** it SHALL fail for the Mail text and SHALL NOT fail for the Back office text

#### Scenario: LNG-009.b Vague amounts are refused
- **GIVEN** the texts `I filed some mails.`, `A few things need you.` and `Due soon.` in the Today screen's catalogue
- **WHEN** the check runs
- **THEN** it SHALL fail for each of them

### Requirement: LNG-010 Weather words from a fixed scale
The state headline SHALL use one of five weather words, held in the shared catalogue under fixed keys: `weather.clear` `All clear.`, `weather.mostly_clear` `Mostly clear.`, `weather.cloudy` `Clouding over.`, `weather.rain` `Rain today.` and `weather.fog` `Foggy.`. No other text SHALL contain a weather word, or the words storm, thunder, lightning or umbrella.

#### Scenario: LNG-010.a The scale is fixed
- **WHEN** the test suite reads the shared English catalogue
- **THEN** its `weather.*` keys SHALL be exactly the five keys above with exactly those texts

#### Scenario: LNG-010.b Weather stays in the headline
- **GIVEN** the texts `Rain today on your account.` and `Storm warning.` in the Money screen's catalogue
- **WHEN** the check runs
- **THEN** it SHALL fail for both
