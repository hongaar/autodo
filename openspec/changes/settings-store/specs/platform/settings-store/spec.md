## Purpose

One store for every setting of an instance and of each of its users: each setting is defined once, with its
key, type, default, plain name and help, and is read, validated, changed, reset and audited the same way, as
values in the UI or as one text document.

## ADDED Requirements

### Requirement: SET-001 Every setting is defined once
Every setting SHALL have one definition with a unique key of lowercase dotted words, a type (text, whole number with range and unit, decimal amount, choice, switch, or list of text), a default, a scope (this instance or each user), a group, a plain name, one line of help, and whether a change takes effect after a restart.

#### Scenario: SET-001.a The definitions are complete
- **WHEN** the test suite lists every setting definition
- **THEN** every key SHALL be unique and match `^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$`, and every definition SHALL have a type, a default that its own validation accepts, a scope, a group, a name and help in English

#### Scenario: SET-001.b The API describes each setting
- **WHEN** a logged-in user requests `GET /api/settings`
- **THEN** every setting SHALL be listed with its key, type, range or options, unit, default, current value, scope, group, whether it is changed and whether it needs a restart

### Requirement: SET-002 Defaults, changed and reset
A setting whose value differs from its default SHALL be changed. Reset SHALL make its value the default again. Setting a value equal to the default SHALL be the same as a reset. Until a setting is changed, a new default in a later version SHALL apply to it.

#### Scenario: SET-002.a Reset
- **GIVEN** `mail.check_minutes` with default `15` set to `30`
- **WHEN** a user resets it
- **THEN** its value SHALL be `15`, it SHALL NOT be changed, and the audit log SHALL record the change from `30` to `15`

#### Scenario: SET-002.b Back to the default by hand
- **GIVEN** `mail.check_minutes` set to `30`
- **WHEN** a user sets it to `15`
- **THEN** it SHALL NOT be changed, and a later version whose default is `10` SHALL give it the value `10`

### Requirement: SET-003 Wrong values are refused
A value that its setting's validation refuses SHALL change nothing. The refusal SHALL carry a stable code (`empty`, `not_a_number`, `out_of_range`, `not_an_option`, `not_on_or_off`, `invalid`) with its numbers or options and the value that was kept.

#### Scenario: SET-003.a Out of range
- **GIVEN** a whole-number setting with range 2 to 30 and value `7`
- **WHEN** a user sets it to `45`
- **THEN** the API SHALL answer `422` with code `out_of_range`, minimum `2`, maximum `30` and kept value `7`, and the value SHALL stay `7`

#### Scenario: SET-003.b The old rules still hold
- **WHEN** a user sets `computer.name` to an empty text, then to 65 characters, then adds the host name `not a host!` to `computer.hostnames`
- **THEN** each SHALL be refused as CFG-003.c refuses them, and nothing SHALL change

### Requirement: SET-004 Every change is audited
Every change of a setting, also a reset and every setting changed by a text save, SHALL be recorded in the audit log with the actor, the key, the old value and the new value.

#### Scenario: SET-004.a One entry per setting
- **WHEN** `alex` saves a text that changes `mail.check_minutes` and `ai.hide_names`
- **THEN** the audit log SHALL hold two entries by `alex`, one for each key with its old and new value

### Requirement: SET-005 Instance and user settings
A setting of this instance SHALL have one value for everyone. A user setting SHALL have one value per user, and each user SHALL see and change only their own. Both kinds SHALL be in every view and in the text.

#### Scenario: SET-005.a Night shift is per user
- **GIVEN** users `alex` and `sam`
- **WHEN** `alex` sets `look.night_shift` to `always`
- **THEN** `alex` SHALL get it as `always`, `sam` SHALL still get the default `follow_device`, and the text of each SHALL show their own value

### Requirement: SET-006 Today's settings live in the store
The instance name, language, LAN access, host names, release check and channel, the AI defaults of LLM-016, the counters of AUT-006 and AUT-007, the mail check interval, the file inbox's default area, the exchange rates switch and the theme SHALL be settings in the store, and the old pages SHALL read and write them through it.

#### Scenario: SET-006.a Old and new show the same value
- **WHEN** a user turns LAN access on through `PUT /api/settings/computer.lan`
- **THEN** the old `Name and home network` page SHALL show it on, the next request from `192.168.1.20` SHALL be handled (CFG-003.a), and the audit log SHALL hold one entry

#### Scenario: SET-006.b An existing instance keeps its values
- **GIVEN** an instance from before this change with the language `nl`, LAN access on and a saved monthly budget of `5.00`
- **WHEN** it starts with this change
- **THEN** `you.language` SHALL be `nl`, `computer.lan` SHALL be on, `ai.monthly_limit` SHALL be `5.00`, all three SHALL be changed, and nothing SHALL have been lost from `/state`

### Requirement: SET-007 Settings as text
The store SHALL be readable as one text: a header comment, then per group a `# <group>` comment and one `<key> = <value>` line per setting, in definition order, with the user settings of the user who asks. Switches SHALL read `on` or `off`, choices their option key, lists their items separated by commas.

#### Scenario: SET-007.a The text
- **GIVEN** an instance at its defaults except `mail.check_minutes = 30`
- **WHEN** a user requests `GET /api/settings/text`
- **THEN** the answer SHALL hold a line `mail.check_minutes = 30` under `# Mail`, one line for every other setting with its default, and a revision number

#### Scenario: SET-007.b The text round-trips
- **WHEN** a user saves the text exactly as it was read
- **THEN** the save SHALL change nothing and say that nothing changes, and no audit entry SHALL be written

### Requirement: SET-008 Checking the text
Checking a text SHALL ignore blank lines and lines starting with `#`, and SHALL report every other line that is wrong with its line number and a code: `unreadable` (not `key = value`), `unknown_key` (with the nearest key, if one is close), `duplicate` (with the line it repeats) or a refusal of SET-003. A line that is left out SHALL keep its value.

#### Scenario: SET-008.a A misspelled key
- **WHEN** a user checks a text with line 12 reading `mail.check_minute = 20`
- **THEN** the answer SHALL report line 12 with code `unknown_key` and the suggestion `mail.check_minutes`

#### Scenario: SET-008.b Every wrong line at once
- **WHEN** a user checks a text whose line 3 is `hello`, whose line 8 repeats a key from line 5, and whose line 9 sets a 2-to-30 setting to `45`
- **THEN** the answer SHALL report line 3 `unreadable`, line 8 `duplicate` of line 5, and line 9 `out_of_range` with 2 and 30, in line order

#### Scenario: SET-008.c Left out keeps its value
- **GIVEN** `mail.check_minutes` set to `30`
- **WHEN** a user saves a text holding only the line `look.motion = off`
- **THEN** `look.motion` SHALL be off and `mail.check_minutes` SHALL still be `30`

#### Scenario: SET-008.d Checking stores nothing
- **WHEN** a user checks a valid text that changes three settings, without saving
- **THEN** the answer SHALL say three settings change, and no value or audit entry SHALL change

### Requirement: SET-009 Saving the text
Saving a text SHALL apply every change in it at once, or none when any line is wrong, and SHALL answer how many settings changed. A save based on an older revision than the store's SHALL be refused with code `stale` and change nothing.

#### Scenario: SET-009.a All or nothing
- **WHEN** a user saves a text that changes two settings correctly and has one wrong line
- **THEN** the API SHALL answer `422` with the wrong line, and neither of the two settings SHALL change

#### Scenario: SET-009.b A valid save
- **WHEN** a user saves a valid text that changes two settings
- **THEN** both SHALL change together, the answer SHALL say two settings changed with the new revision, and the audit log SHALL hold two entries

#### Scenario: SET-009.c Someone changed it meanwhile
- **GIVEN** `alex` read the text at revision 4, and `sam` then changed `mail.check_minutes`
- **WHEN** `alex` saves a text based on revision 4
- **THEN** the API SHALL answer `409` with code `stale`, and nothing SHALL change

### Requirement: SET-010 No secrets in the store
No setting SHALL hold a password, API key, token, recovery key or other credential. The store, its API and its text SHALL never contain one.

#### Scenario: SET-010.a The text holds no secret
- **GIVEN** a model connection saved with the key `sk-test-0123456789abcdef` and a user with a synthetic password
- **WHEN** a user reads `GET /api/settings` and `GET /api/settings/text`
- **THEN** neither answer SHALL contain the key, the password or any six-character part of either
