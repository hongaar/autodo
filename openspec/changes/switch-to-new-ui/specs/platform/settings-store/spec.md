## ADDED Requirements

### Requirement: SET-012 Wrong values are refused
A value that its setting's validation refuses SHALL change nothing. The refusal SHALL carry a stable code (`empty`, `not_a_number`, `out_of_range`, `not_an_option`, `not_on_or_off`, `invalid`) with its numbers or options and the value that was kept.

#### Scenario: SET-012.a Out of range
- **GIVEN** the whole-number setting `mail.check_minutes`, with range 5 to 1440 and value `15`
- **WHEN** a user sets it to `2`
- **THEN** the API SHALL answer `422` with code `out_of_range`, minimum `5`, maximum `1440` and kept value `15`, and the value SHALL stay `15`

#### Scenario: SET-012.b Name and host names are checked
- **WHEN** a user sets `computer.name` to an empty text, then to 65 characters, then adds the host name `not a host!` to `computer.hostnames`
- **THEN** each SHALL be refused, with the code `empty`, `out_of_range` and `invalid`, and nothing SHALL change

### Requirement: SET-011 Settings live in the store
The instance name, language, LAN access, host names, release check and channel, the AI defaults of LLM-016, the
counters of AUT-006 and AUT-007, the mail check interval, the file inbox's default area, the exchange rates switch
and the theme SHALL be settings in the store, and every part of autodo SHALL read them from it.

#### Scenario: SET-011.a A setting takes effect
- **WHEN** a user turns LAN access on through `PUT /api/settings/computer.lan`
- **THEN** This computer SHALL show it on, the next request from `192.168.1.20` SHALL be handled (CTR-005), and
  the audit log SHALL hold one entry

## MODIFIED Requirements

### Requirement: SET-008 Checking the text
Checking a text SHALL ignore blank lines and lines starting with `#`, and SHALL report every other line that is wrong with its line number and a code: `unreadable` (not `key = value`), `unknown_key` (with the nearest key, if one is close), `duplicate` (with the line it repeats) or a refusal of SET-012. A line that is left out SHALL keep its value.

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

## REMOVED Requirements

### Requirement: SET-003 Wrong values are refused
**Reason**: The old server-rendered UI is removed (ADR 0018). One scenario compared with the old pages' rules.

**Migration**: SET-012 holds the same rule with the name and host-name checks stated on their own.

### Requirement: SET-006 Today's settings live in the store
**Reason**: The old server-rendered UI is removed (ADR 0018). No old pages are left to read the store.

**Migration**: SET-011 lists the settings the store holds.

