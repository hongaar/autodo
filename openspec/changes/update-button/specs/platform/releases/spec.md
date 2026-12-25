## ADDED Requirements

### Requirement: REL-024 A newer release on Today
While a newer version is available and the release check is on, Today SHALL show one notice under the cards, with the update of REL-025 or REL-026, or a way to the steps, and `Not now`. The notice SHALL NOT be a card: it SHALL NOT count for the headline or for `and N more`. `Not now` SHALL put it away for that user until a newer version than that one is available.

#### Scenario: REL-024.a Under the cards
- **GIVEN** `1.2.0` is available while `1.1.0` runs, and five cards
- **WHEN** a user opens Today
- **THEN** three cards and `and 2 more` SHALL be shown, and the notice that autodo `1.2.0` is out under them

#### Scenario: REL-024.b Not the weather
- **GIVEN** `1.2.0` is available, no cards, and nothing due within 7 days
- **WHEN** a user opens Today
- **THEN** the headline SHALL be `clear` and the notice SHALL be shown

#### Scenario: REL-024.c Not now
- **GIVEN** the notice for `1.2.0`
- **WHEN** `alex` presses `Not now`, and later `1.2.1` becomes available
- **THEN** the notice SHALL leave Today for `alex` and stay for `sam`, and return for `alex` with `1.2.1`

#### Scenario: REL-024.d Nothing newer
- **GIVEN** the running version is the newest, or the release check is off
- **WHEN** a user opens Today
- **THEN** there SHALL be no notice

### Requirement: REL-025 Updating on the computer autodo runs on
When the container was started with `AUTODO_UPDATE_LINK=1` and the page was opened as `localhost`, This installation and Today SHALL offer `Update`, which SHALL open the launcher's link (LCH-025). The page SHALL then say what the browser and the launcher ask, offer to try again or stop waiting, and load again by itself once another version runs.

#### Scenario: REL-025.a Update opens the link
- **GIVEN** `1.2.0` is available, `AUTODO_UPDATE_LINK=1`, and the page is open at `https://localhost:8443/`
- **WHEN** `alex` presses `Update` on This installation, or on Today
- **THEN** the page SHALL open a link of the scheme `autodo` and say that it waits for the launcher's window

#### Scenario: REL-025.b Back after the update
- **GIVEN** the page waits, and autodo stops answering and then answers as `1.2.0`
- **WHEN** the page notices
- **THEN** it SHALL load again and show the login

#### Scenario: REL-025.c From another device
- **GIVEN** `1.2.0` is available and `AUTODO_UPDATE_LINK=1`
- **WHEN** a user opens This installation at `https://192.168.1.20:8443/`
- **THEN** there SHALL be no `Update`, and the steps SHALL be offered

#### Scenario: REL-025.d Stop waiting
- **GIVEN** the page waits for the launcher's window
- **WHEN** the user presses `Stop waiting`
- **THEN** `Update` SHALL be offered again

### Requirement: REL-026 Updating tonight
When a task on the host asked whether an update is wanted (CTR-011) in the last 48 hours, This installation and Today SHALL offer `Update tonight`, which SHALL store that an update is wanted, recorded with the user as actor. While it is wanted, This installation SHALL say so and offer to take it back. Once a version at least as new as the available one runs, it SHALL no longer be wanted.

#### Scenario: REL-026.a Asked for tonight
- **GIVEN** `1.2.0` is available and a task asked 20 hours ago
- **WHEN** `alex` presses `Update tonight`
- **THEN** an update SHALL be wanted, the audit log SHALL name `alex`, and This installation SHALL say that autodo updates tonight

#### Scenario: REL-026.b Taken back
- **GIVEN** an update is wanted
- **WHEN** `sam` presses `Don't update`
- **THEN** no update SHALL be wanted, and `Update tonight` SHALL be offered again

#### Scenario: REL-026.c No task has looked
- **GIVEN** `1.2.0` is available, and no task ever asked, or the last one asked 49 hours ago
- **WHEN** a user opens This installation
- **THEN** `Update tonight` SHALL NOT be offered, and the steps SHALL be

#### Scenario: REL-026.d It didn't start
- **GIVEN** the task reported that `1.2.0` did not start (CTR-011)
- **WHEN** a user opens This installation
- **THEN** it SHALL say that autodo tried `1.2.0` and went back, and offer to try again tonight

### Requirement: REL-027 The nightly script
The NAS guide SHALL give one script for DSM's Task Scheduler. Unless an update is wanted, it SHALL end after asking. Else it SHALL pull the new image, stop autodo, copy the state volume, start the new image and wait for health. When that fails, it SHALL restore the copy and the earlier image and report the version (CTR-011). It SHALL touch no other service, and SHALL keep one copy.

#### Scenario: REL-027.a Nothing wanted
- **GIVEN** a fake `docker` that records every call, and no update wanted
- **WHEN** the script runs
- **THEN** it SHALL record the question and no pull, stop, run or volume command

#### Scenario: REL-027.b A successful update
- **GIVEN** an update is wanted, and the new image becomes healthy
- **WHEN** the script runs
- **THEN** it SHALL record the pull before the stop, the copy of the state volume before the start, and commands for no service but autodo's

#### Scenario: REL-027.c The new version doesn't start
- **GIVEN** an update is wanted, and the new image never becomes healthy
- **WHEN** the script runs
- **THEN** the state SHALL be restored from the copy, the earlier image SHALL run again, and the version that did not start SHALL be reported

#### Scenario: REL-027.d The pull or the copy fails
- **GIVEN** the pull fails, or the copy fails for lack of space
- **WHEN** the script runs
- **THEN** the earlier image SHALL be running at the end, with its state untouched

## MODIFIED Requirements

### Requirement: REL-022 A newer release in This installation
While a newer version is available and the release check is on, This installation SHALL say that autodo
`<version>` is available. The app SHALL NOT download or install anything itself: it SHALL offer the update that fits the
install (REL-025, REL-026), or else the steps for updating on the computer autodo runs on. Turning the release check off SHALL
forget the kept result.

#### Scenario: REL-022.a The newer version is named
- **GIVEN** the release check is on and `1.2.0` is available while `1.1.0` runs
- **WHEN** `alex` opens This installation
- **THEN** its version SHALL say that autodo `1.2.0` is available, with the steps for updating when neither REL-025 nor REL-026 applies

#### Scenario: REL-022.b Turning the check off clears it
- **GIVEN** `1.2.0` is available
- **WHEN** a user sets `updates.release_check` off
- **THEN** This installation SHALL show no available version
