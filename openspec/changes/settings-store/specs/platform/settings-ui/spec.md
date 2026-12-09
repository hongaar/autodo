## ADDED Requirements

### Requirement: CFG-016 Settings, the short list
The Settings section of the Back office SHALL open on the short list: about a dozen sentences under You, Areas, Trust, Today, Look and Cost, each with its setting's control inside the sentence. A choice SHALL show all its options as pills. A refused value SHALL be shown in a line under its sentence that says what was kept. A sentence whose setting is not registered SHALL NOT be shown.

#### Scenario: CFG-016.a A choice as pills
- **WHEN** a user opens Settings
- **THEN** the sentence for `look.night_shift` SHALL show "Follow this device", "Always" and "Never" as pills with the current one filled, and pressing "Always" SHALL set it at once without a Save button

#### Scenario: CFG-016.b A refused number
- **GIVEN** the setting behind "\"Soon\" means the next … days" has range 2 to 30 and value `7`
- **WHEN** a user types `45` in its field and leaves it
- **THEN** a line in stamp red under the sentence SHALL say it has to be from 2 to 30 and that 7 was kept, and the value SHALL stay `7`

#### Scenario: CFG-016.c Only registered settings
- **GIVEN** a build in which no slice has registered `today.soon_days`
- **WHEN** a user opens Settings
- **THEN** the Today group SHALL NOT show the sentence about "soon", and the other sentences SHALL be shown

### Requirement: CFG-017 All settings
All settings SHALL show every setting in one table grouped by group, each row with its name, help, key and the control for its type. Search SHALL match names, help and keys. A changed row SHALL be marked "Changed" with a reset, and "Changed only (n)" SHALL filter to those. A refused value SHALL be shown next to its field.

#### Scenario: CFG-017.a Search covers keys and help
- **WHEN** a user types `minutes` and then `newsletter` in the search
- **THEN** the first SHALL list `mail.check_minutes` by its key, the second SHALL list every setting whose name or help holds the word, and the count line SHALL say how many of all settings are shown

#### Scenario: CFG-017.b Changed only and reset
- **GIVEN** three settings that differ from their defaults
- **WHEN** a user presses "Changed only (3)" and then the reset of one row
- **THEN** the table SHALL show those three rows, then two, with the label "Changed only (2)", and the reset setting SHALL have its default again

#### Scenario: CFG-017.c Same store, every view
- **WHEN** a user changes `look.motion` in All settings and then opens the short list and Edit as text
- **THEN** both SHALL show the new value

### Requirement: CFG-018 Edit as text
Edit as text SHALL show the text of SET-007 in an editor with line numbers, check it while the user types, colour the numbers of wrong lines in stamp red and list each with its reason and any suggestion. Save SHALL be disabled until every line is valid and something changes, and SHALL then say how many settings change.

#### Scenario: CFG-018.a A wrong line blocks Save
- **WHEN** a user changes line 12 to `mail.check_minute = 20`
- **THEN** the number 12 SHALL turn stamp red, a box SHALL say that line 12 names an unknown setting and suggest `mail.check_minutes`, and Save SHALL be disabled

#### Scenario: CFG-018.b Saving
- **WHEN** the user corrects the key and presses Save
- **THEN** before saving the page SHALL say that one setting changes, and after saving All settings SHALL show `mail.check_minutes` as `20`, marked changed

### Requirement: CFG-019 Change how this works
"Change how this works" on a card, a receipt line or a shelf SHALL open All settings filtered to the settings behind that thing, with a way to show all settings again.

#### Scenario: CFG-019.a From a thing to its settings
- **WHEN** a user opens All settings with the filter `mail.check_minutes,mail.noise_folder`
- **THEN** only those settings that exist SHALL be listed, the page SHALL say it is filtered, and "Show all settings" SHALL remove the filter
