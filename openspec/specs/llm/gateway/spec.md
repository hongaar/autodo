# llm/gateway Specification

## Purpose

The single way autodo calls a language model: workloads declared by modules, all sent to the one model the user
chose, with names and identifiers hidden before anything goes to a model not on this computer, a wait with its
reason when it must, and a log of everything that leaves the machine (constitution P5, ADR 0020).

## Requirements

### Requirement: LLM-001 Workloads are declared
Every model call SHALL name a declared workload. A declaration SHALL give a name, a description, an input JSON schema, an output JSON schema with a `confidence` between 0 and 1, whether tool calls are needed and a typical context size. A call to an undeclared workload, or with input that fails the input schema, SHALL be refused before any model is called.

#### Scenario: LLM-001.a Declared workloads are listed
- **WHEN** the workloads are listed
- **THEN** `mail.triage` SHALL be there with its description and context size, and no workload SHALL be named `redact.entities`

#### Scenario: LLM-001.b Undeclared workloads are refused
- **WHEN** a module calls the gateway with the workload `unknown.workload`
- **THEN** the call SHALL fail as `unknown workload`, and no provider SHALL be contacted

#### Scenario: LLM-001.c Invalid input is refused
- **WHEN** a module calls a declared workload with input that lacks a required field
- **THEN** the call SHALL fail as `invalid input`, naming the field, and no provider SHALL be contacted

### Requirement: LLM-006 Work waits when the model cannot be used
When no model is chosen, the chosen model is not reachable or not usable on this instance (CON-004), the budget is reached (LLM-008), or the name finder cannot run (RED-010), the call SHALL return `waiting` with its reason (`no model chosen`, `no model reachable`, `budget reached` or `names could not be hidden`), and nothing SHALL be sent to any provider for it. The caller decides when to try again. Per workload, how many calls waited in the last 7 days and the most recent reason SHALL be kept.

#### Scenario: LLM-006.a Nothing reachable
- **GIVEN** a chosen model whose host refuses connections
- **WHEN** a workload is called
- **THEN** the call SHALL return `waiting` with the reason `no model reachable`

#### Scenario: LLM-006.b Waiting is visible
- **GIVEN** three calls of a workload that waited today for `names could not be hidden`
- **WHEN** the waiting of that workload is read
- **THEN** it SHALL be `3 waiting in the last 7 days` with the reason `names could not be hidden`

### Requirement: LLM-008 Costs and monthly budgets
A call to a priced model (CON-019) SHALL record its cost: tokens times their price per million, summed and rounded up to a whole micro-unit, in integers only, in the currency `ai.currency` (default `USD`). The setting `ai.monthly_limit` MAY hold one monthly budget. Once this calendar month's (UTC) cost reaches it, calls to a model not on this computer SHALL wait with the reason `budget reached`. Privacy (CFG-012) SHALL show the cost against the budget.

#### Scenario: LLM-008.a Cost arithmetic
- **GIVEN** a model priced at `0.15` per million input tokens and `0.60` per million output tokens
- **WHEN** a call uses 1,234 input tokens and 567 output tokens
- **THEN** its recorded cost SHALL be `526` micro-units (`0.000526`)

#### Scenario: LLM-008.b A reached budget keeps work off the cloud
- **GIVEN** a monthly limit of `1.00`, `0.50` spent this month by one workload and `0.50` by another, and a reachable chosen model that is not on this computer
- **WHEN** a workload is called
- **THEN** the model SHALL receive nothing and the call SHALL wait with the reason `budget reached`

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

### Requirement: LLM-010 Provider adapters
The `openai_compatible` and `anthropic` provider kinds SHALL ask the model for output matching the workload's output schema, and SHALL report the answer, the tokens, the duration and whether the answer hit the output limit. A successful HTTP answer without model output SHALL be a provider error. Both, and the LLM-011 doubles, SHALL pass one contract suite that also checks an unreachable server, a refused host (CON-002), a non-JSON answer and an answer without output.

#### Scenario: LLM-010.a OpenAI-compatible endpoint
- **GIVEN** a local test server speaking the OpenAI chat completions API
- **WHEN** a workload is called through an `openai_compatible` connection to it
- **THEN** the server SHALL receive a request carrying the workload's output schema as its response format, and the result SHALL hold the parsed answer and the token counts the server reported

#### Scenario: LLM-010.b Anthropic endpoint
- **GIVEN** a local test server speaking the Anthropic messages API
- **WHEN** a workload is called through an `anthropic` connection to it
- **THEN** the server SHALL receive a request that constrains the answer to the workload's output schema, and the result SHALL hold the parsed answer and the token counts the server reported

#### Scenario: LLM-010.c One contract for every provider
- **WHEN** the provider contract suite runs
- **THEN** it SHALL run against `openai_compatible`, `anthropic`, `fake` and `record_replay`, and each SHALL pass every case

#### Scenario: LLM-010.d An error in a successful answer
- **GIVEN** an `openai_compatible` connection with base URL `http://127.0.0.1:<port>` whose server answers HTTP 200 with `{"error": "Unexpected endpoint"}`
- **WHEN** a workload is called through it
- **THEN** the adapter SHALL fail with a provider error saying the server answered without a model output and suggesting an address that ends in `/v1`, and the message SHALL NOT hold the server's text

### Requirement: LLM-011 Test doubles, no network in tests
A scripted `fake` provider and a `record_replay` provider SHALL exist for development and tests and SHALL NOT be offered as provider kinds in the UI. The replay provider SHALL answer from synthetic cassettes in the repository and SHALL fail without contacting any server when a request has no cassette. Recording a cassette SHALL require an explicit opt-in. The test suite SHALL refuse every connection to a non-loopback address.

#### Scenario: LLM-011.a Replay without a cassette fails closed
- **WHEN** the replay provider gets a request for which no cassette exists
- **THEN** it SHALL fail as `no cassette`, naming the request's hash, and no network connection SHALL be opened

#### Scenario: LLM-011.b Tests cannot reach the internet
- **WHEN** code under test opens a connection to a non-loopback address
- **THEN** the connection SHALL be refused and the test SHALL fail with a message naming the address

### Requirement: LLM-014 Following a call's progress
A caller SHALL be able to follow a call's progress: it SHALL be told `hiding names` before the name finder runs on a request for an online model, and the model's name just before it is called.

#### Scenario: LLM-014.a Each model as it is tried
- **GIVEN** a chosen model `local-test` on this computer
- **WHEN** a workload is called with a progress listener
- **THEN** the listener SHALL be told `local-test`, and SHALL NOT be told `hiding names`

#### Scenario: LLM-014.b Told when names are hidden
- **GIVEN** a chosen online model `small-1`
- **WHEN** a workload is called with a progress listener
- **THEN** the listener SHALL be told `hiding names`, then `small-1`, in that order

### Requirement: LLM-015 Why an answer was not valid
For every answer that is not valid, the call SHALL keep a reason: `empty`, `cut off at the output limit`, `not JSON`, `not an object`, `wrong shape at <JSON path>` or `no confidence`. A reason SHALL NOT hold any answer text. A call whose answer is not valid SHALL fail with `no valid output`, naming the model and its reason. A `confidence` above 1 and at most 100 SHALL be read as a percentage. An answer whose confidence is below `ai.threshold` SHALL be returned marked `low confidence`.

#### Scenario: LLM-015.a An answer cut off at the output limit
- **GIVEN** a chosen model that stops at the output limit with half a JSON object
- **WHEN** a workload is called
- **THEN** the call SHALL fail with `no valid output`, naming that model and `cut off at the output limit`

#### Scenario: LLM-015.b A wrong shape is named by its path
- **GIVEN** a model whose answer is JSON in which `tool_calls/0/input` is the string `synthetic-marker-7f3a` instead of an object
- **WHEN** the workload is called
- **THEN** the error SHALL name `wrong shape at tool_calls/0/input` and SHALL NOT contain `synthetic-marker-7f3a`

#### Scenario: LLM-015.c A confidence given as a percentage
- **GIVEN** `ai.threshold` `0.70` and a chosen model that answers validly with confidence `95`, then with `50`, then with `150`
- **WHEN** a workload is called three times
- **THEN** the first answer SHALL be accepted with confidence `0.95`, the second SHALL be returned with confidence `0.50` marked `low confidence`, and the third SHALL fail with `wrong shape at confidence`

### Requirement: LLM-017 Thinking
The setting `ai.thinking` SHALL say whether the model may think before it answers: `off` or `on`. The setting SHALL reach the model as its provider understands it: `off` as `reasoning_effort: "none"` for `openai_compatible` and `thinking: {type: "disabled"}` for `anthropic`; `on` by leaving the parameter out, with an output limit of 4096 tokens and a timeout of 300 s for a model on this computer. A server that answers HTTP 400 to the parameter SHALL be asked once more without it.

#### Scenario: LLM-017.a Thinking off for an OpenAI-compatible server
- **GIVEN** thinking `off` and an `openai_compatible` connection to a local test server
- **WHEN** a workload is called
- **THEN** the server SHALL receive `reasoning_effort: "none"`

#### Scenario: LLM-017.b Thinking off for Anthropic
- **GIVEN** thinking `off` and an `anthropic` connection to a local test server
- **WHEN** a workload is called
- **THEN** the server SHALL receive `thinking: {"type": "disabled"}`

#### Scenario: LLM-017.c A refused setting is dropped
- **GIVEN** a test server that answers HTTP 400 to any request carrying the thinking parameter, and a valid answer otherwise
- **WHEN** a workload is called through it with thinking `off`
- **THEN** the server SHALL receive two requests, the second without the parameter, and the call SHALL be answered

#### Scenario: LLM-017.d Thinking on gives the answer room
- **GIVEN** thinking `on`
- **WHEN** a workload is called through `openai_compatible` and through `anthropic`
- **THEN** neither request SHALL carry a thinking parameter, and both SHALL allow 4096 output tokens

#### Scenario: LLM-017.e The setting in the defaults
- **WHEN** a user sets `ai.thinking` on
- **THEN** the next call of a workload SHALL be sent with thinking on, and the audit log SHALL record the change

### Requirement: LLM-018 Embedding workloads
A workload MAY be declared as an embedding workload, whose input is a list of at most 64 texts and whose result is one vector per text, all from one model. It SHALL be sent to the model of LLM-021, with waiting (LLM-006), but without confidence.

#### Scenario: LLM-018.a Embeddings stay local by default
- **GIVEN** `ai.model` set to an online model and `ai.embedding_model` set to the local embedding model `local-embed`
- **WHEN** `index.embed` is called
- **THEN** only `local-embed` SHALL receive the texts, and the egress log SHALL have no entry for the call

#### Scenario: LLM-018.b Only embedding models embed
- **WHEN** a user sets `ai.embedding_model` to a model that is not an embedding model, or `ai.model` to an embedding model
- **THEN** it SHALL be refused and the setting SHALL NOT change

#### Scenario: LLM-018.c One model for all texts of a call
- **GIVEN** an embedding model that answers vectors of length 768
- **WHEN** `index.embed` is called with three texts
- **THEN** the call SHALL return three vectors of length 768 and name the model that made them

### Requirement: LLM-019 Embedding calls are private like any other
An embedding call to a model not on this computer SHALL be redacted like any input (RED-001, RED-002, RED-005, RED-009), logged in the egress log (LLM-009) with the input field `texts`, and count its input tokens towards costs (LLM-008). The `openai_compatible` kind SHALL send it to the `/embeddings` path of the base URL and report the vectors, tokens and duration; an answer with more or fewer vectors than texts SHALL be a provider error.

#### Scenario: LLM-019.a A cloud embedding call
- **GIVEN** `ai.embedding_model` set to an online embedding model on a test server speaking the OpenAI embeddings API, priced at `0.02` per million input tokens
- **WHEN** `index.embed` is called with a text holding `NL91ABNA0417164300`
- **THEN** the server SHALL receive the text with a placeholder instead of the IBAN at the path `/v1/embeddings`, and the egress log SHALL show one entry with workload `index.embed`, field `texts`, the tokens, the cost and `ok`

#### Scenario: LLM-019.b Too few vectors
- **GIVEN** a local embedding server that answers two vectors for three texts
- **WHEN** `index.embed` is called with three texts
- **THEN** the call SHALL fail with a provider error saying the answer held 2 vectors for 3 texts

### Requirement: LLM-020 One model does every task
The setting `ai.model` SHALL name one model of a connected AI service (CON-021), or nothing. Every workload except embedding workloads (LLM-018) SHALL be sent to that model and to no other. A request to a model on this computer (CON-001) SHALL carry the input unchanged; any other SHALL be redacted first (RED-001, RED-009). Choosing a model SHALL take effect at the next call and be audited.

#### Scenario: LLM-020.a Every task goes to the chosen model
- **GIVEN** the services `laptop` (a local test server on `127.0.0.1`) and `online` (a test server standing in for a public host), each offering a model, and `ai.model` set to the model of `online`
- **WHEN** `mail.triage`, `scope.assign` and `chat.respond` are called
- **THEN** `online` SHALL receive all three calls, `laptop` SHALL receive nothing, and each request SHALL have been redacted

#### Scenario: LLM-020.b A model on this computer gets the text as it is
- **GIVEN** `ai.model` set to the model of `laptop`
- **WHEN** a workload is called with input holding `Jan Jansen` and `NL91ABNA0417164300`
- **THEN** `laptop` SHALL receive both unchanged, and the egress log SHALL have no entry for the call

#### Scenario: LLM-020.c Changing the model
- **GIVEN** `ai.model` set to the model of `online`
- **WHEN** a user sets it to the model of `laptop` and a workload is called
- **THEN** only `laptop` SHALL receive the call, and the audit log SHALL record the old and the new model

#### Scenario: LLM-020.d No model chosen
- **GIVEN** a connected service and no model chosen
- **WHEN** a workload is called
- **THEN** the call SHALL return `waiting` with the reason `no model chosen`, and no request SHALL be sent

### Requirement: LLM-021 The model for searching by meaning
The setting `ai.embedding_model` SHALL name one embedding model (CON-015) of a connected service, or nothing. Embedding workloads SHALL be sent to it alone. While it names nothing, embedding workloads SHALL return `waiting` with the reason `searching by meaning is off` without sending anything.

#### Scenario: LLM-021.a The embedding model embeds
- **GIVEN** `ai.model` set to `local-chat` and `ai.embedding_model` set to `local-embed`
- **WHEN** `index.embed` and then `chat.respond` are called
- **THEN** `local-embed` SHALL receive only the `index.embed` call and `local-chat` only the `chat.respond` call

#### Scenario: LLM-021.b Searching by meaning is off
- **GIVEN** `ai.embedding_model` naming nothing
- **WHEN** `index.embed` is called
- **THEN** it SHALL return `waiting` with the reason `searching by meaning is off`, and no model SHALL receive a request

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
