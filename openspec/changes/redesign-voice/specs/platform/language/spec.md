## ADDED Requirements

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
