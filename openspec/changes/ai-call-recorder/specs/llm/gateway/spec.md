## MODIFIED Requirements

### Requirement: LLM-009 Egress log
Every request sent to a model that is not on this computer SHALL be logged, whatever its outcome, with: time, actor, instance, service and host, model id, workload, names of the input fields sent, SHA-256 of the body sent, tokens, cost, duration, outcome, and how many values were replaced by placeholders. No input or output text SHALL be stored; only the recorder (LLM-023) MAY hold it, in memory. Privacy (CFG-012) SHALL list the latest entries, newest first.

#### Scenario: LLM-009.a A cloud call is logged
- **WHEN** a workload sends the input fields `subject` and `body` to the online model `small-1` of the service `online` and gets an answer
- **THEN** the egress log SHALL hold one entry naming `online`, its host, the model id `small-1`, the workload, the fields `subject, body`, the SHA-256 of the body sent, the tokens, the cost, the duration and `ok`

#### Scenario: LLM-009.b No payloads are kept
- **GIVEN** the recorder off, and a cloud call whose input held the text `synthetic-marker-7f3a`
- **WHEN** the database and every answer of Privacy are searched for `synthetic-marker-7f3a`
- **THEN** it SHALL NOT be found

#### Scenario: LLM-009.c Local calls are not egress
- **WHEN** a workload is answered by a model on this computer
- **THEN** the egress log SHALL have no entry for it, while the call SHALL still be measured (MSC-010)

#### Scenario: LLM-009.d The count of masked values
- **GIVEN** an input holding two different IBANs and the name `Jan Jansen`
- **WHEN** a workload sends it to an online model
- **THEN** the egress log entry SHALL record 3 masked values, and neither IBAN nor the name

### Requirement: LLM-022 Thinking passed on
When a model returns thinking text with its answer (the `reasoning_content` of an `openai_compatible` answer, the
thinking blocks of an `anthropic` answer), a caller following the call's progress (LLM-014) SHALL be told that
text. For a model not on this computer, placeholders in it SHALL be restored as in the answer (RED-002). Thinking
text SHALL NOT be written to the database, a log or a file; only the recorder (LLM-023) MAY hold it, in memory.

#### Scenario: LLM-022.a Thinking from an OpenAI-compatible server
- **GIVEN** an `openai_compatible` local test server that answers with `reasoning_content` `Look in Papers first.`
- **WHEN** a workload is called with a progress listener
- **THEN** the listener SHALL be told the thinking `Look in Papers first.`

#### Scenario: LLM-022.b Thinking from Anthropic
- **GIVEN** an `anthropic` local test server that answers with a thinking block `Look in Papers first.` before the text
- **WHEN** a workload is called with a progress listener
- **THEN** the listener SHALL be told the thinking `Look in Papers first.`, and the answer SHALL be the text alone

#### Scenario: LLM-022.c Names put back in thinking
- **GIVEN** a chosen online model that thinks with the placeholder it was sent for the name `Noor Jansen`
- **WHEN** a workload is called with a progress listener
- **THEN** the listener SHALL be told the thinking with `Noor Jansen` in place of the placeholder

#### Scenario: LLM-022.d Thinking in a recorded call
- **GIVEN** the recorder on, and a model that thinks `synthetic-marker-5b1c` before its answer
- **WHEN** a workload is called
- **THEN** the recorded call SHALL hold that thinking, and neither the database nor the log SHALL

## ADDED Requirements

### Requirement: LLM-023 The recorder
A user SHALL be able to turn on a recorder that keeps the text of model calls in the memory of the running process. It SHALL be off when autodo starts. It SHALL stop by itself 24 hours after it was turned on. It SHALL keep at most the last 50 calls and at most 10 MB of text, dropping the oldest first. Stopping it, by a user or by itself, SHALL delete every recorded call at once.

#### Scenario: LLM-023.a Off by default
- **GIVEN** an instance that was just started
- **WHEN** a workload is called
- **THEN** no call SHALL be recorded

#### Scenario: LLM-023.b It stops after a day
- **GIVEN** the recorder turned on at 09:40, with recorded calls
- **WHEN** it is 09:40 the next day
- **THEN** the recorder SHALL be off, no recorded call SHALL be left, and the audit log SHALL say that it stopped by itself

#### Scenario: LLM-023.c Stopping deletes
- **GIVEN** the recorder on, with recorded calls
- **WHEN** a user stops it and turns it on again
- **THEN** there SHALL be no recorded calls

#### Scenario: LLM-023.d The oldest drop out
- **GIVEN** the recorder on
- **WHEN** 51 calls are made
- **THEN** the last 50 SHALL be recorded, and the first SHALL be gone

#### Scenario: LLM-023.e At most 10 MB
- **GIVEN** the recorder on, with 9 MB of recorded text
- **WHEN** a call with 2 MB of text is made
- **THEN** it SHALL be recorded, and the oldest calls SHALL be gone until at most 10 MB is left

#### Scenario: LLM-023.f Checks and vectors are left out
- **GIVEN** the recorder on
- **WHEN** a service is checked (CON-005) and an embedding workload is called (LLM-018)
- **THEN** neither SHALL be recorded

### Requirement: LLM-024 What a recorded call holds
A recorded call SHALL hold its time, workload, model and service, duration, tokens, cost, confidence and outcome; the instructions and the input exactly as they were sent; the answer exactly as it came back, also when it was not valid, with the reason (LLM-015); the thinking the model returned; and every placeholder with its original value and what replaced it (RED-012). A recorded call SHALL NOT hold a password, API key or other registered secret.

#### Scenario: LLM-024.a What was sent and what came back
- **GIVEN** the recorder on and a chosen online model that answers with the placeholder it was sent for `Jan Jansen`
- **WHEN** a workload is called with a text that names `Jan Jansen`
- **THEN** the recorded call SHALL hold the input and the answer with the placeholder, and the placeholder with the value `Jan Jansen`

#### Scenario: LLM-024.b An answer that was not usable
- **GIVEN** the recorder on and a model that stops at the output limit with half a JSON object
- **WHEN** a workload is called
- **THEN** the recorded call SHALL hold that half answer and the reason `cut off at the output limit`

#### Scenario: LLM-024.c A model on this computer
- **GIVEN** the recorder on and a chosen model on this computer
- **WHEN** a workload is called with a text that names `Jan Jansen`
- **THEN** the recorded call SHALL hold the text as it was, and no placeholders

### Requirement: LLM-025 Recorded text stays in memory
Recorded text SHALL NOT be written to the database, a log, a file, a backup or cloud storage, and SHALL be gone after a restart. Turning the recorder on and off SHALL be in the audit log, without any text.

#### Scenario: LLM-025.a Nothing reaches a disk
- **GIVEN** the recorder on, and a recorded call whose input, answer and hidden values hold different marker texts
- **WHEN** the database, the log, the instance's state folder and a cloud storage copy made after the call are searched for the markers
- **THEN** none SHALL be found

#### Scenario: LLM-025.b A restart empties it
- **GIVEN** the recorder on, with recorded calls
- **WHEN** autodo restarts
- **THEN** the recorder SHALL be off, with no recorded calls
