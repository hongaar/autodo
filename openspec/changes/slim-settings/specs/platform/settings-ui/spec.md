## ADDED Requirements

### Requirement: CFG-037 Regional settings
The Back office section Regional settings SHALL hold the choices that count for everyone on the instance: the
language (LNG-001) and the time format (LNG-012), each as pills that apply at once. It SHALL say that they count
for everyone who logs in, and its state line on the Back office home SHALL name the language and the time format.

#### Scenario: CFG-037.a The language for everyone
- **GIVEN** `alex` and `sam` on an English instance
- **WHEN** `alex` opens Regional settings and presses "Nederlands"
- **THEN** `region.language` SHALL be `nl`, `alex`'s page SHALL turn Dutch without a reload, and `sam`'s next
  page SHALL be Dutch too

#### Scenario: CFG-037.b The time format
- **WHEN** a user opens Regional settings and presses "12-hour"
- **THEN** `region.time_format` SHALL be `12h`, and the Back office home SHALL say English and 12-hour time

### Requirement: CFG-038 What AI may cost, in Connections
The AI group of Connections SHALL show this month's AI cost against the monthly limit (LLM-008), with `Change the
limit`, a sheet for the limit and the currency the AI services bill in.

#### Scenario: CFG-038.a Changing what AI may cost
- **GIVEN** a monthly limit of `10.00` in `EUR` and `3.12` spent this calendar month
- **WHEN** a user presses `Change the limit` in the AI group of Connections, sets the limit to `15` and saves
- **THEN** the row SHALL say 3.12 of 15.00 spent this month, `ai.monthly_limit` SHALL be `15.00`, and the audit
  log SHALL record the change
- **AND WHEN** the user empties the limit and saves
- **THEN** the row SHALL say there is no limit, and `ai.monthly_limit` SHALL be empty

### Requirement: CFG-039 Your look, in Your profile
Your profile (CFG-032) SHALL hold a Look group: night shift (UIX-006), text size and motion (UIX-030), as pills
that apply at once and count for the user who is logged in only.

#### Scenario: CFG-039.a Your look
- **GIVEN** `alex` with night shift `follow_device` and `sam` with `never`
- **WHEN** `alex` presses night shift "Always" and text size "Large" in Your profile
- **THEN** `look.night_shift` SHALL be `always` and `look.text_size` SHALL be `large` for `alex`, and `sam`'s
  look SHALL stay as it was

## MODIFIED Requirements

### Requirement: CFG-007 The Back office home
The Back office (`/office`, opened from your menu, UIX-027) SHALL use the plain `sheet` background with no area paper and no rail, and offer "Back to Today". It SHALL list nine sections in this order: What I did, What I may do, What I know, Connections, Areas, Regional settings, Privacy, This installation, Settings, each with one state line that the API works out from data the instance already keeps.

#### Scenario: CFG-007.a State at a glance
- **GIVEN** an instance with 38 actions applied since yesterday and none undone, the mailbox `alex@example.com` reachable and `studio@example.com` needing a new sign-in, and 3 settings that differ from their defaults
- **WHEN** `alex` opens the Back office from the avatar menu
- **THEN** the nine sections SHALL be listed in order, What I did SHALL say 38 things since yesterday and nothing put back, Connections SHALL say that one mailbox needs you, and Settings SHALL say that 3 settings differ from how they came

#### Scenario: CFG-007.b Plain and apart from the daily app
- **GIVEN** the area `Household` chosen in the area switch
- **WHEN** a user opens the Back office on a phone and on a wide screen
- **THEN** the page SHALL have the `sheet` background and no area paper, the bottom bar and the rail SHALL NOT be shown, the sections SHALL be a list on the phone and a menu on the left on the wide screen, and "Back to Today" SHALL return to Today with `Household` still chosen

### Requirement: CFG-012 Privacy
Privacy SHALL say this month's AI cost against the monthly limit (LLM-008), with a way to change the limit in Connections, show *Hide names first* (RED-011) with its state and a way to change it in Connections, say that identifiers such as IBANs are always hidden (RED-001), list what was sent last, and list what never leaves this computer. It SHALL name the chosen model and whether it is on this computer.

#### Scenario: CFG-012.a Cost against the limit
- **GIVEN** a monthly limit of `10.00` and `3.12` spent this calendar month
- **WHEN** a user opens Privacy
- **THEN** it SHALL state 3.12 of 10 spent, and that at the limit autodo stops sending and says so on Today

#### Scenario: CFG-012.b The masking switch
- **GIVEN** a chosen online model `model-a`
- **WHEN** a user opens Privacy
- **THEN** it SHALL say that `model-a` runs online, show *Hide names first* as on, and say that identifiers are always hidden, whatever the switch says

#### Scenario: CFG-012.c What was sent, without the text
- **GIVEN** a cloud call of the workload `mail.summarise` that sent the fields `subject` and `body`, with 6 entities masked
- **WHEN** a user unfolds it in "What was sent last"
- **THEN** it SHALL show the time, the task in words, the fields sent and the count of masked items, and SHALL NOT show any input or output text

### Requirement: CFG-017 All settings
Settings SHALL open on every setting in one table by group, also those another section changes, each row with its name, help, key and control. Search SHALL match names, help and keys. A changed row SHALL be marked "Changed" with a reset, and "Changed only (n)" SHALL filter to those. A refused value SHALL be shown next to its field. An area's paper (CFG-033) is no setting.

#### Scenario: CFG-017.a Search covers keys and help
- **WHEN** a user types `minutes` and then `newsletter` in the search
- **THEN** the first SHALL list `mail.check_minutes` by its key, the second SHALL list every setting whose name or help holds the word, and the count line SHALL say how many of all settings are shown

#### Scenario: CFG-017.b Changed only and reset
- **GIVEN** three settings that differ from their defaults
- **WHEN** a user presses "Changed only (3)" and then the reset of one row
- **THEN** the table SHALL show those three rows, then two, with the label "Changed only (2)", and the reset setting SHALL have its default again

#### Scenario: CFG-017.c Same store, every view
- **WHEN** a user changes `look.motion` in Settings and then opens Your profile and Edit as text
- **THEN** both SHALL show the new value

#### Scenario: CFG-017.d The table is the page
- **GIVEN** the areas `Household` and `Business`
- **WHEN** a user opens Settings
- **THEN** the table SHALL be shown at once with no short list and no tabs, it SHALL list `look.night_shift`,
  `region.language` and `ai.monthly_limit` among the others, and no row SHALL be for an area's paper

#### Scenario: CFG-017.e The rows line up
- **WHEN** a user opens Settings on a wide screen
- **THEN** each row's name SHALL start at the same left edge as its group's name and line, and its control
  SHALL end at the line's right edge

## REMOVED Requirements

### Requirement: CFG-016 Settings, the short list
**Reason**: The owner wants Settings to be the raw list of every setting. The choices people change most now
have a home of their own: the look in Your profile (CFG-039), the language and time format in Regional settings
(CFG-037), the AI cost in Connections (CFG-038). Trust is in What I may do (CFG-009).
**Migration**: The rule that no area paper is a setting moves to CFG-017.
