## MODIFIED Requirements

### Requirement: USR-009 Changes in This computer
This computer (CFG-013) SHALL list the latest 100 events of logins, logouts, user changes, recovery, setting
changes and job runs, newest first, each with its time, actor and one line saying what happened. The server SHALL
send what happened as a code with its facts, and the line SHALL be written in the user's language. It SHALL never
show a password, key or other secret.

#### Scenario: USR-009.a Listing events
- **GIVEN** `alex` logged in, added `sam` and changed the LAN setting
- **WHEN** `alex` opens This computer
- **THEN** its changes SHALL show those three events newest first, each with its time, actor `user:alex` and a
  line saying what happened

#### Scenario: USR-009.b Changes in the user's language
- **GIVEN** the language `nl`, and `alex` added the todo `Pay the rent`
- **WHEN** `alex` opens the changes on This computer
- **THEN** the change SHALL say in Dutch that `alex` added the todo `Pay the rent`, and no change SHALL be shown
  as an English sentence
