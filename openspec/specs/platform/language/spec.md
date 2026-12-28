# platform/language Specification

## Purpose

Gives each instance one language, Nederlands or English, that the web UI and the assistant both follow: every visible text comes from one table with an English and a Dutch text, dates and amounts use the language's format, and workloads that write for people are told the language. Eval sets cover Dutch so models are scored on Dutch mail too.

## Requirements

### Requirement: LNG-001 One language per instance
Each instance SHALL have one language, `Nederlands` (`nl`) or `English` (`en`), the instance setting `region.language`, chosen in Regional settings (CFG-037). The
login screen, every screen behind it and the recovery sheet SHALL be in it, with a matching `lang` attribute on
the entry page. Setting up, before its language question, SHALL follow the browser's `Accept-Language`: Dutch
when it prefers `nl`, otherwise English.

#### Scenario: LNG-001.a Existing instances stay English
- **GIVEN** settings with no `region.language`
- **WHEN** a user logs in and opens Today
- **THEN** the app SHALL be in English with `lang="en"`, and Regional settings SHALL show `English` as the language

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

#### Scenario: LNG-002.e What autodo reports about itself is translated
- **GIVEN** a Dutch instance whose cloud storage is not connected, a paper of kind `invoice`, a question whether two people are the same, and a VAT return due for quarter 4 of 2026
- **WHEN** a user opens This installation, the paper, Today and its outlook
- **THEN** each check on This installation and what to do about it SHALL read in Dutch, the paper's kind SHALL read `Factuur`, the question SHALL read in Dutch with the two names as they are, and the period SHALL read `kwartaal 4 van 2026`; the backend SHALL send codes and facts for these, never English sentences

### Requirement: LNG-003 The assistant writes in the instance language
A workload that writes text for people (such as `chat.respond`, `mail.triage`, `mail.extract_actions`, `memory.update`) SHALL get one fixed sentence naming the instance language in its instructions, and SHALL write its reply, reasons, todo titles, facts and rules in it. Other workloads SHALL NOT get the sentence. It SHALL pass through redaction and the egress log like the rest of the instructions. Stored texts SHALL NOT be rewritten when the language changes.

#### Scenario: LNG-003.a The language travels with the request
- **GIVEN** a Dutch instance and a fake model connection
- **WHEN** a user sends a chat message, and a synthetic mail is triaged, and `scope.assign` is called
- **THEN** the instructions of the first two requests SHALL contain the Dutch-language sentence, the `scope.assign` request SHALL NOT, and the egress log SHALL record the calls as before

#### Scenario: LNG-003.b A language change keeps stored texts
- **GIVEN** a Dutch instance with a todo `Factuur betalen` created from mail and a chat reply in Dutch
- **WHEN** a user switches the instance to English and a new mail is triaged
- **THEN** the old todo and chat reply SHALL be unchanged, and the new request SHALL carry the English-language sentence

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

### Requirement: LNG-011 Eval sets and the name finder cover Dutch
The eval sets of `mail.triage`, `mail.extract_actions` and `chat.respond`, and the synthetic redaction set of the name finder (RED-009), SHALL each include synthetic Dutch cases, marked with their language. An eval case SHALL be run with the language sentence of its own language (LNG-003). The developer harness (MSC-005) SHALL print the accuracy per language for a workload whose eval set has cases in both.

#### Scenario: LNG-011.a Dutch cases exist
- **WHEN** the test suite loads the packaged eval sets and the redaction set
- **THEN** each of `mail.triage`, `mail.extract_actions` and `chat.respond` SHALL have at least three cases marked `nl` and three marked `en`, the redaction set SHALL have at least 50 of each, and every value in them SHALL pass the synthetic-fixture lint

#### Scenario: LNG-011.b Accuracy per language
- **GIVEN** a test server that answers every English `mail.triage` case correctly and one of three Dutch cases
- **WHEN** a developer runs the harness for `mail.triage` against it
- **THEN** it SHALL print the overall accuracy and, per language, `English 1.00` and `Nederlands 0.33`

### Requirement: LNG-012 One time format per instance
Each instance SHALL have one time format, the setting `region.time_format`: `24h` (default, `13:30`) or `12h`
(`1:30 PM`). Every time of day on every screen SHALL follow it, in either language. Dates and amounts SHALL keep
following the language.

#### Scenario: LNG-012.a Twelve-hour times
- **GIVEN** an English instance with `region.time_format` `12h` and a backup last made at 15:05
- **WHEN** a user opens the Back office home
- **THEN** the Connections line SHALL say the backup was made at 3:05 PM

#### Scenario: LNG-012.b The default is 24-hour
- **GIVEN** a Dutch instance with no `region.time_format` and a backup last made at 15:05
- **WHEN** a user opens the Back office home
- **THEN** the Connections line SHALL give the time as 15:05

### Requirement: LNG-013 Mail goes by the names on the Mail page
Wherever a user reads how a mail was sorted, it SHALL go by the names of the Mail page: `Needs you`, `For reading` or put away. No text of any catalogue SHALL call mail noise, fyi, ruis or an action mail. A workload that writes text for people SHALL get those names in its instructions, in the instance language, with the request not to write the category names. Stored texts SHALL NOT be rewritten.

#### Scenario: LNG-013.a A category name in a catalogue
- **GIVEN** the text `Mail that is noise goes to` in the Back office's catalogue, and the Dutch texts `Hij is fyi.` and `Weg als ruis.` in Today's
- **WHEN** the check runs
- **THEN** it SHALL fail for each of them, and SHALL report no such word in autodo's own catalogues

#### Scenario: LNG-013.b The assistant knows the names
- **GIVEN** an instance language, `en` or `nl`
- **WHEN** the instructions of `chat.respond`, `mail.triage`, `mail.extract_actions`, `memory.update` and `scope.assign` are made
- **THEN** the first four SHALL hold the Mail page's names for its folders in that language, and `scope.assign` SHALL NOT

#### Scenario: LNG-013.c Learned examples and changes
- **GIVEN** a mail whose category a user changed from `needs review` to `noise`
- **WHEN** a user opens What I know, and the Logbook
- **THEN** What I know SHALL say that mail like it is put away, the change SHALL say `Not sorted yet` and `Put away`, and neither SHALL show `noise` or `needs review`

### Requirement: LNG-014 One word for one thing
A thing SHALL have one name in each language, everywhere in the app: a mail or paper autodo is done with is put away (`opgeborgen`), and `Put away` (`Opgeborgen`) is the name of the page that lists it; a thing to do is a todo; what a user turns down is removed; storage online is cloud storage (`cloudopslag`); a name or number kept from an AI is hidden (`verborgen`). The gate SHALL fail, naming the file, the key and the right word, for a text with another word for one of these.

#### Scenario: LNG-014.a Another word for the same thing
- **GIVEN** the English texts `I filed it.`, `A card.` and `ID card`, and the Dutch texts `Weggelegd.` and `Op het bonnetje.`
- **WHEN** the check runs
- **THEN** it SHALL fail for each of them except `ID card`, and SHALL report no such word in autodo's own catalogues

### Requirement: LNG-015 The assistant names its language first
A workload that writes text for people SHALL be asked to answer first which language it writes in, before any text. An answer without it SHALL still be used. `memory.update` SHALL get its examples of such texts in the instance language. When it names another language, or a rule or reason starts with `I`, `you` or `your` in Dutch or `ik`, `je`, `jij` or `jouw` in English, its proposals SHALL NOT be made, and what happened SHALL be read again at the next run, without a second call in this one.

#### Scenario: LNG-015.a Language comes first
- **GIVEN** a Dutch instance and a fake model connection
- **WHEN** a synthetic mail is triaged and `scope.assign` is called
- **THEN** the first property the triage request asks for SHALL be the language, and the `scope.assign` request SHALL NOT ask for it

#### Scenario: LNG-015.b Learned in the wrong language
- **GIVEN** a Dutch instance with new episodes and a fake model that names `en` and proposes a rule
- **WHEN** the `memory-update` job runs, and runs again with a model that names `nl` and proposes a rule
- **THEN** the first run SHALL make one call and no proposal, and the second SHALL propose the rule

#### Scenario: LNG-015.c Half English, half Dutch
- **GIVEN** a Dutch instance with new episodes and a fake model that names `nl` and proposes the rule `I put meldingen van Example Shop opgeborgen.`
- **WHEN** the `memory-update` job runs, and runs again with a model that proposes `Ik berg meldingen van Example Shop op.`
- **THEN** the first run SHALL make no proposal, the second SHALL propose the rule, and the instructions of both SHALL hold a Dutch example of a rule and no English one

### Requirement: LNG-016 What autodo writes by rule
A text autodo writes by a fixed rule, without a model, SHALL be written in the instance language: the title of a todo, a question and its answers, and a fact, with the label of its key. Names, papers' titles and amounts in it SHALL stay as they are. Where another spec gives such a text in English, it is the text on an English instance. Stored texts SHALL NOT be rewritten when the language changes.

#### Scenario: LNG-016.a Every one has both languages
- **WHEN** the registered fact keys with a deadline rule and the texts written by rule are read
- **THEN** each key SHALL have a label in English and in Dutch, and each text SHALL exist in both with the same placeholders

#### Scenario: LNG-016.b Subscriptions and contracts on a Dutch instance
- **GIVEN** a Dutch instance, a new subscription `Example Streaming` that rose from `€ 11,99` to `€ 13,99`, an energy contract `Example Energy` ending `2027-02-01` and a contract `Opvangcontract` ending `2027-01-15`
- **WHEN** the daily check runs on `2026-12-15`
- **THEN** the todos SHALL be `Nieuw abonnement: Example Streaming. Houden?`, `Aanbiedingen vergelijken: Example Energy, energie` and `Beslissen over verlengen: Opvangcontract`, and the question SHALL be `Example Streaming ging omhoog van € 11,99 naar € 13,99 per maand. Houden?` with the answers `Houden` and `Ik zeg het op`

#### Scenario: LNG-016.c A bank permission that ends
- **GIVEN** a Dutch instance with the bank `Fakebank`, whose permission ends within 14 days
- **WHEN** the daily check runs
- **THEN** exactly one todo `Vernieuw de verbinding met je bank: Fakebank` SHALL exist
