## ADDED Requirements

### Requirement: CFG-046 Recording AI calls from Privacy
Privacy SHALL offer to record AI calls (LLM-023). Before it starts, it SHALL say what is kept, for how long, that it is in memory only, and who can look. While it is on, Privacy SHALL say who turned it on and when it stops, offer to stop and delete, and list the recorded calls, newest first, each with its task, time, how sure the model was, and a mark when its answer was not usable. It SHALL show the newest 10 with a way to the rest.

#### Scenario: CFG-046.a Turning it on asks first
- **WHEN** a user presses "Record for a day" in Privacy
- **THEN** a side sheet SHALL say what is kept and who can look, and recording SHALL start only when the user confirms there

#### Scenario: CFG-046.b While it is on
- **GIVEN** `alex` turned the recorder on, and 2 calls were made, of which one answer was not valid
- **WHEN** `sam` opens Privacy
- **THEN** it SHALL say that Alex turned it on and when it stops, list both calls with the newest first, and mark the one that was not usable

#### Scenario: CFG-046.c Stop and delete
- **GIVEN** the recorder on, with recorded calls
- **WHEN** a user presses "Stop and delete"
- **THEN** Privacy SHALL say that recording is off, and SHALL list no recorded calls

### Requirement: CFG-047 Look inside a call
A recorded call SHALL open in a side sheet that shows what was sent, what came back and what was hidden (LLM-024). Placeholders SHALL be marked in the text, and pressing one SHALL show its original value in its place, and the placeholder again when pressed once more. The instructions SHALL be folded until asked for. A call of a model on this computer SHALL offer to try the name hiding (RED-012). A call made for a chat SHALL be listed and opened only for the user whose chat it is.

#### Scenario: CFG-047.a A placeholder and its value
- **GIVEN** a recorded call in which `Jan Jansen` was sent as `[NAME_1]`
- **WHEN** a user opens it and presses `[NAME_1]` in the text
- **THEN** `Jan Jansen` SHALL stand in its place, and "What was hidden" SHALL list `Jan Jansen`, sent as `[NAME_1]`, by the name finder

#### Scenario: CFG-047.b An answer that was not usable
- **GIVEN** a recorded call whose answer was cut off at the output limit
- **WHEN** a user opens it
- **THEN** it SHALL show the answer as it came back, and say that it was cut off

#### Scenario: CFG-047.c Trying the name hiding
- **GIVEN** a recorded call of a model on this computer whose text names `Jan Jansen`
- **WHEN** a user presses "Try the name hiding" and then "Show what was really sent"
- **THEN** the text SHALL first show `[NAME_1]`, with a line that nothing was sent, and then `Jan Jansen` again

#### Scenario: CFG-047.d Someone else's chat
- **GIVEN** the recorder on, and a question that `sam` asked in Find
- **WHEN** `alex` opens Privacy, and asks the API for that recorded call
- **THEN** the call SHALL NOT be listed or counted, and the API SHALL answer that it does not exist

### Requirement: CFG-048 How the model does
Privacy SHALL show, for the chosen model over the last 30 days and per task, how many answers it gave, how many were not usable, how many it was unsure about, the median duration, and the cost for a model that is not on this computer. It SHALL use only the measurements every call leaves (MSC-010), whether or not the recorder is on.

#### Scenario: CFG-048.a Per task
- **GIVEN** the chosen online model answered `mail.triage` 10 times in the last 30 days, of which 1 was not valid and 2 were marked `low confidence`, and once more 31 days ago
- **WHEN** a user opens Privacy
- **THEN** sorting mail SHALL show 10 answers, 1 not usable and 2 unsure, with the median duration and the cost of those 10

#### Scenario: CFG-048.b Only the chosen model
- **GIVEN** another model that answered in the last 30 days, before the user chose the current one
- **WHEN** a user opens Privacy
- **THEN** the numbers SHALL be those of the current model only
