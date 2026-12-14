## ADDED Requirements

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

## MODIFIED Requirements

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
