# llm/gateway Specification

## Purpose

The single way autodo calls a language model: workloads declared by modules, a policy per workload set by the
users, and a router that picks a model per call within that policy, waits when it must, and logs everything
that leaves the machine (constitution P5, ADR 0008).

## Requirements

### Requirement: LLM-001 Workloads are declared
Every model call SHALL name a declared workload. A declaration SHALL give a name, a description, an input JSON schema, an output JSON schema with a `confidence` between 0 and 1, a redaction profile (RED-004), whether tool calls are needed, a typical context size, a minimum quality and a default policy. A call to an undeclared workload, or with input that fails the input schema, SHALL be refused before any model is called. The workloads page SHALL list every workload.

#### Scenario: LLM-001.a Declared workloads are listed
- **WHEN** a user opens the workloads page
- **THEN** it SHALL list `redact.entities` with its description, profile, context size, minimum quality and current policy

#### Scenario: LLM-001.b Undeclared workloads are refused
- **WHEN** a module calls the gateway with the workload `unknown.workload`
- **THEN** the call SHALL fail as `unknown workload`, and no provider SHALL be contacted

#### Scenario: LLM-001.c Invalid input is refused
- **WHEN** a module calls a declared workload with input that lacks a required field
- **THEN** the call SHALL fail as `invalid input`, naming the field, and no provider SHALL be contacted

### Requirement: LLM-002 Policy per workload
Each workload SHALL have a policy: a mode (`local_only`, `local_first` or `cloud_only`), under `cloud_only` a cloud start class (`cloud_small` or `cloud_large`), an escalation threshold between 0 and 1, `without_local_redaction` (`send` or `wait`), a judge sample rate and an optional monthly budget. A user MAY set its mode; everything else SHALL come from the defaults (LLM-016). Locked workloads keep their declared policy. Changes SHALL be validated, apply to the next call and be audited.

#### Scenario: LLM-002.a Defaults come from the declaration
- **GIVEN** the locked workload `redact.entities`, declared `local_only`
- **WHEN** a user saves the defaults with `cloud_only`
- **THEN** the workloads page SHALL still show `redact.entities` as `local_only` without a form, and only a `local` model SHALL receive its calls

#### Scenario: LLM-002.b A user changes the policy
- **GIVEN** defaults with cloud start class `cloud_large`
- **WHEN** a user sets the mode of a workload to `cloud_only`
- **THEN** the next call SHALL go to a `cloud_large` model, and the audit log SHALL record the old and new mode

#### Scenario: LLM-002.c Invalid policies are refused
- **WHEN** a user submits the mode `everywhere` for a workload, or defaults with a threshold of `1.5` or a negative budget
- **THEN** the page SHALL name the problem and nothing SHALL change

### Requirement: LLM-003 Candidates
The router SHALL consider only models of the classes the mode allows (`local_only`: `local`; `cloud_only`: `cloud_small` and `cloud_large`; `local_first`: all three) that this instance may use (CON-004). It SHALL try classes in the order `local`, `cloud_small`, `cloud_large`, starting at `local`, or at the cloud start class under `cloud_only`. Within a class, models with an eval result (MSC-002) SHALL come first, by accuracy then median latency; the others follow by name.

#### Scenario: LLM-003.a `local_only` never leaves the machine
- **GIVEN** a `local_only` workload, no reachable local model, and a reachable cloud model
- **WHEN** the workload is called
- **THEN** the cloud model SHALL receive nothing and the call SHALL wait (LLM-006)

#### Scenario: LLM-003.b `cloud_only` skips local models
- **GIVEN** a `cloud_only` workload and reachable local and cloud models
- **WHEN** the workload is called
- **THEN** the local model SHALL receive nothing except, for the entities profile, the `redact.entities` call (RED-003)

#### Scenario: LLM-003.c Better-scoring models come first
- **GIVEN** two `cloud_small` models with eval accuracy `0.70` and `0.90` on the workload, and a third without any eval result
- **WHEN** a `cloud_only` workload with cloud start class `cloud_small` is called
- **THEN** the model with `0.90` SHALL be tried first, then the one with `0.70`, then the unmeasured one

### Requirement: LLM-004 Cascade and escalation
An answer SHALL be accepted when it is valid JSON matching the output schema and its `confidence` is at least the escalation threshold, or escalation is paused (LLM-012). Otherwise the router SHALL escalate to the first candidate of the next allowed class. When no higher class is allowed or reachable, it SHALL return the last valid answer marked `low confidence`; with no valid answer, the call SHALL fail as `no valid output`. Each escalation SHALL be recorded (MSC-001).

#### Scenario: LLM-004.a Low confidence escalates
- **GIVEN** a `local_first` workload with threshold `0.8`, a local model answering with confidence `0.55` and a `cloud_small` model answering with `0.92`
- **WHEN** the workload is called
- **THEN** the result SHALL be the `cloud_small` answer, and the call SHALL record one escalation from `local`

#### Scenario: LLM-004.b Invalid output escalates
- **GIVEN** a local model that answers with JSON missing a required field
- **WHEN** a `local_first` workload is called and a `cloud_small` model answers validly
- **THEN** the result SHALL be the `cloud_small` answer

#### Scenario: LLM-004.c Top of the cascade
- **GIVEN** a `local_first` workload whose only reachable models are a local one answering with confidence `0.55`
- **WHEN** the workload is called
- **THEN** the result SHALL be that answer marked `low confidence`

#### Scenario: LLM-004.d No valid answer anywhere
- **WHEN** every reachable allowed model answers with output that does not match the schema
- **THEN** the call SHALL fail as `no valid output`, and every attempt SHALL be recorded

### Requirement: LLM-005 Unreachable models are skipped
When a candidate cannot be reached (connection refused, timeout, a `5xx` or `429` answer), the router SHALL try the next candidate, first in the same class and then in the next allowed class. Such a failure SHALL NOT count as an escalation.

#### Scenario: LLM-005.a Failover within a class
- **GIVEN** two `cloud_small` models, the first of which refuses connections
- **WHEN** a `cloud_only` workload is called
- **THEN** the second model SHALL answer, and the call SHALL record the first as `unreachable`

### Requirement: LLM-006 Work waits when nothing allowed is reachable
When the policy, the bindings, reachability, the budget (LLM-008) or `without_local_redaction` (LLM-007) leave no model to try, the call SHALL return `waiting` with its reason (`no model reachable`, `no local redaction` or `budget reached`), and nothing SHALL be sent to any provider for it. The caller decides when to try again. The workloads page SHALL show, per workload, how many calls waited in the last 7 days and the most recent reason.

#### Scenario: LLM-006.a Nothing reachable
- **GIVEN** a `local_first` workload and no reachable model
- **WHEN** the workload is called
- **THEN** the call SHALL return `waiting` with the reason `no model reachable`

#### Scenario: LLM-006.b Waiting is visible
- **GIVEN** three calls of a workload that waited today for `no local redaction`
- **WHEN** a user opens the workloads page
- **THEN** that workload SHALL show `3 waiting in the last 7 days` and the reason `no local redaction`

### Requirement: LLM-007 Without local redaction: send or wait
When a call with the entities profile would go to a cloud model and no entity redaction ran (RED-003), the `without_local_redaction` setting of the defaults SHALL decide. With `send`, the call SHALL go out with the pattern rules only (RED-001) and its egress log entry SHALL say `entities not redacted`. With `wait`, the call SHALL wait with the reason `no local redaction`, explaining what failed and what to do. The defaults SHALL offer it only while *Hide names first* (RED-004) is on.

#### Scenario: LLM-007.a `send` goes out with the pattern rules only
- **GIVEN** defaults with *Hide names first* on and `without_local_redaction: send`, no reachable local model and a reachable cloud model
- **WHEN** a workload is called with input holding `Jan Jansen` and `NL91ABNA0417164300`
- **THEN** the cloud model SHALL receive `Jan Jansen` and a placeholder instead of the IBAN, and the egress log entry SHALL say `entities not redacted`

#### Scenario: LLM-007.b `wait` holds the call
- **GIVEN** the same situation with `without_local_redaction: wait`
- **WHEN** the workload is called
- **THEN** the cloud model SHALL receive nothing and the call SHALL wait with the reason `no local redaction`

#### Scenario: LLM-007.c The setting is visible
- **WHEN** a user opens the defaults on the workloads page, then chooses *Don't hide names*
- **THEN** the defaults SHALL first show `without_local_redaction`, then hide it, and no workload SHALL offer it

#### Scenario: LLM-007.d The waiting reason explains itself
- **GIVEN** `without_local_redaction: wait`, a cloud model, and a local model `laptop` whose entity answer stops at the output limit
- **WHEN** a user sends a chat message that goes to the cloud model
- **THEN** the chat SHALL say that names couldn't be hidden on this computer, naming `laptop` and `cut off at the output limit`, that nothing was sent to the cloud, and that the user can check the local AI or choose *Send anyway*

### Requirement: LLM-008 Costs and monthly budgets
A call to a priced model SHALL record its cost: tokens times their price per million, summed and rounded up to a whole micro-unit, in integers only. Prices and budgets SHALL share one currency, set on the workloads page (default `USD`). The defaults MAY hold one monthly budget for all workloads together. Once their cost this calendar month (UTC) reaches it, cloud models SHALL NOT be candidates. The page SHALL show this month's cost per workload and in total.

#### Scenario: LLM-008.a Cost arithmetic
- **GIVEN** a model priced at `0.15` per million input tokens and `0.60` per million output tokens
- **WHEN** a call uses 1,234 input tokens and 567 output tokens
- **THEN** its recorded cost SHALL be `526` micro-units (`0.000526`)

#### Scenario: LLM-008.b A reached budget keeps work off the cloud
- **GIVEN** a budget of `1.00` in the defaults, `0.50` spent this month by one workload and `0.50` by another, a `local_first` workload whose local model answers with low confidence, and a reachable cloud model
- **WHEN** the workload is called
- **THEN** the cloud model SHALL receive nothing and the result SHALL be the local answer marked `low confidence`; under `cloud_only` the call SHALL wait with the reason `budget reached`

### Requirement: LLM-009 Egress log
Every request sent to a model that is not `local` SHALL be logged, whatever its outcome, with: time, actor, instance, connection and host, model id, workload, names of the input fields sent, SHA-256 of the request body sent, tokens, cost, duration, outcome, whether entities were redacted, and how many values were replaced by placeholders before sending. No input or output text SHALL be stored. An egress log page SHALL list the entries newest first, with filters by workload and by connection.

#### Scenario: LLM-009.a A cloud call is logged
- **WHEN** a workload sends the input fields `subject` and `body` to `cloud-small` and gets an answer
- **THEN** the egress log SHALL show one entry naming `cloud-small`, its host, the model id, the workload, the fields `subject, body`, the SHA-256 of the body sent, the tokens, the cost, the duration and `ok`

#### Scenario: LLM-009.b No payloads are kept
- **GIVEN** a cloud call whose input held the text `synthetic-marker-7f3a`
- **WHEN** the database and the egress log page are searched for `synthetic-marker-7f3a`
- **THEN** it SHALL NOT be found

#### Scenario: LLM-009.c Local calls are not egress
- **WHEN** a workload is answered by a `local` model only
- **THEN** the egress log SHALL have no entry for it, while its measurements SHALL still be recorded (MSC-001)

#### Scenario: LLM-009.d The count of masked values
- **GIVEN** an input holding two different IBANs
- **WHEN** a workload sends it to a cloud model
- **THEN** the egress log entry SHALL record 2 masked values, and neither IBAN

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

### Requirement: LLM-012 Escalation pauses while the local model agrees with the user
Each `local_first` workload SHALL have a graduation setting: on (default) or off, a window N (default `50`) and a rate X (default `0.90`). While on and at least a share X of the last N outcomes (MSC-006) on its local answers are `agree`, a schema-valid local answer SHALL be accepted whatever its confidence; invalid output SHALL still escalate. The workloads page SHALL show the pause and share, and each start and end SHALL be audited with actor `assistant`.

#### Scenario: LLM-012.a Escalation pauses
- **GIVEN** a `local_first` workload with threshold `0.8`, N `50` and X `0.90`, and 46 `agree` among the last 50 outcomes on local answers
- **WHEN** the local model answers validly with confidence `0.55`
- **THEN** that answer SHALL be accepted without escalation, and the workloads page SHALL show escalation paused at `92%`

#### Scenario: LLM-012.b The pause ends when agreement drops
- **GIVEN** the paused workload from LLM-012.a
- **WHEN** two more `disagree` outcomes are recorded, leaving 44 of the last 50, and the local model answers with confidence `0.55`
- **THEN** the call SHALL escalate, and the audit log SHALL record that the pause ended

#### Scenario: LLM-012.c Invalid output still escalates
- **GIVEN** the paused workload from LLM-012.a
- **WHEN** the local model answers with JSON missing a required field
- **THEN** the call SHALL escalate to `cloud_small`

#### Scenario: LLM-012.d Too few outcomes
- **GIVEN** a `local_first` workload with 20 outcomes, all `agree`, and N `50`
- **WHEN** the local model answers with low confidence
- **THEN** the call SHALL escalate as usual

### Requirement: LLM-013 A named model
A caller SHALL be able to name one model for a call. The router SHALL try only that model, and only if its class is one the policy mode allows (LLM-003) and this instance may use it. It SHALL NOT escalate from it (LLM-004), and redaction, `without_local_redaction` (LLM-007), budgets (LLM-008) and the egress log (LLM-009) SHALL apply as for any call. When it cannot be tried or is unreachable, the call SHALL wait with the reason `no model reachable` (LLM-006).

#### Scenario: LLM-013.a A named model does not escalate
- **GIVEN** a `local_first` workload with threshold `0.8`, a local model `local-test` answering with confidence `0.3`, and a reachable `cloud_small` model
- **WHEN** the workload is called naming `local-test`
- **THEN** the result SHALL be the answer of `local-test`, and the `cloud_small` model SHALL receive nothing

#### Scenario: LLM-013.b A named model outside the mode
- **GIVEN** a `local_only` workload and a reachable `cloud_small` model `cloud-small`
- **WHEN** the workload is called naming `cloud-small`
- **THEN** `cloud-small` SHALL receive nothing and the call SHALL wait with the reason `no model reachable`

### Requirement: LLM-014 Following a call's progress
A caller SHALL be able to follow a call's progress: it SHALL be told each model's name and class just before that model is tried, and, when names are hidden on a local model first (RED-003), that local model's name before the entity pass.

#### Scenario: LLM-014.a Each model as it is tried
- **GIVEN** the models of LLM-004.a
- **WHEN** the workload is called with a progress listener
- **THEN** the listener SHALL be told the local model with class `local`, then the `cloud_small` model with class `cloud_small`, in that order

#### Scenario: LLM-014.b Told when names are hidden
- **GIVEN** a reachable local model `local-test`, a reachable `cloud_small` model `cloud-small`, *Hide names first* on in the defaults, and a `cloud_only` workload
- **WHEN** the workload is called with a progress listener
- **THEN** the listener SHALL be told `redacting` with `local-test`, then `cloud-small` with class `cloud_small`, in that order

### Requirement: LLM-015 Why an answer was not valid
For every answer that is not valid, the router SHALL keep a reason: `empty`, `cut off at the output limit`, `not JSON`, `not an object`, `wrong shape at <JSON path>` or `no confidence`. A reason SHALL NOT hold any answer text. When a call ends as `no valid output`, the error SHALL name the last model that answered and its reason. A `confidence` above 1 and at most 100 SHALL be read as a percentage.

#### Scenario: LLM-015.a An answer cut off at the output limit
- **GIVEN** a `local_only` workload whose only model stops at the output limit with half a JSON object
- **WHEN** the workload is called
- **THEN** the call SHALL fail with `no valid output`, naming that model and `cut off at the output limit`

#### Scenario: LLM-015.b A wrong shape is named by its path
- **GIVEN** a model whose answer is JSON in which `tool_calls/0/input` is the string `synthetic-marker-7f3a` instead of an object
- **WHEN** the workload is called
- **THEN** the error SHALL name `wrong shape at tool_calls/0/input` and SHALL NOT contain `synthetic-marker-7f3a`

#### Scenario: LLM-015.c A confidence given as a percentage
- **GIVEN** a `local_only` workload whose model answers validly but with confidence `95`
- **WHEN** the workload is called
- **THEN** the answer SHALL be accepted with confidence `0.95`; with confidence `150` the call SHALL fail with `wrong shape at confidence`

### Requirement: LLM-016 Defaults
The workloads page SHALL offer defaults for every policy field and *Hide names first* (RED-004). Until a user saves them, they SHALL be: `local_first`, threshold `0.70`, *Hide names first* on, `wait`, judge rate `0.05`, thinking off (LLM-017) and no budget. Every workload but a locked or embedding one (LLM-018) SHALL use the defaults, except for a mode a user set on it (LLM-002). Changes SHALL be validated and audited.

#### Scenario: LLM-016.a The defaults apply to every task
- **GIVEN** a workload `example.a` without its own mode, `example.b` set to `local_only`, and reachable local and `cloud_small` models
- **WHEN** a user saves the defaults with `cloud_only` and cloud start class `cloud_small`
- **THEN** the next call of `example.a` SHALL go to the `cloud_small` model, `example.b` SHALL still reach only the local model, and the page SHALL show `example.a` with *Use defaults*

#### Scenario: LLM-016.b A task goes back to the defaults
- **GIVEN** the settings of LLM-016.a
- **WHEN** a user sets the mode of `example.b` to *Use defaults*
- **THEN** the next call of `example.b` SHALL go to the `cloud_small` model, and the audit log SHALL record the change

#### Scenario: LLM-016.c Recommended defaults before the first save
- **GIVEN** a workload declared `local_only` with threshold `0.9`, and no saved defaults
- **WHEN** a user opens the workloads page and the workload is called
- **THEN** the defaults SHALL show `local_first` and `0.70`, and the call SHALL be routed `local_first` with threshold `0.70`

#### Scenario: LLM-016.d Invalid defaults are refused
- **WHEN** a user submits defaults without a mode, or with `without_local_redaction: later`
- **THEN** the page SHALL name the problem next to the field and the defaults SHALL NOT change

### Requirement: LLM-017 Thinking
The defaults SHALL say whether models may think before they answer: `off` or `on`. The setting SHALL reach the model as its provider understands it: `off` as `reasoning_effort: "none"` for `openai_compatible` and `thinking: {type: "disabled"}` for `anthropic`; `on` by leaving the parameter out, with an output limit of 4096 tokens and a local timeout of 300 s. A server that answers HTTP 400 to the parameter SHALL be asked once more without it.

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
- **WHEN** a user turns thinking on in the defaults on the workloads page
- **THEN** the defaults SHALL show it on, the next call of a workload SHALL be sent with thinking on, and the audit log SHALL record the change

### Requirement: LLM-018 Embedding workloads
A workload MAY be declared as an embedding workload, whose input is a list of at most 64 texts and whose result is one vector per text, all from one model. Its candidates SHALL be the embedding connections (CON-015) its mode allows, in the order of LLM-003, with failover (LLM-005) and waiting (LLM-006), but without confidence, escalation, judging or eval runs. Its mode SHALL be its declared one until a user sets one. `index.embed` SHALL be declared `local_only`.

#### Scenario: LLM-018.a Embeddings stay local by default
- **GIVEN** saved defaults with `cloud_only`, a reachable cloud embedding model and no local embedding model
- **WHEN** `index.embed` is called
- **THEN** the cloud model SHALL receive nothing, the call SHALL wait with the reason `no model reachable`, and the workloads page SHALL show `index.embed` as `local_only`

#### Scenario: LLM-018.b Only embedding models embed
- **GIVEN** reachable local models `local-chat` and `local-embed`, the latter an embedding connection
- **WHEN** `index.embed` and then `chat.respond` are called
- **THEN** `local-embed` SHALL receive only the `index.embed` call and `local-chat` only the `chat.respond` call

#### Scenario: LLM-018.c One model for all texts of a call
- **GIVEN** two local embedding models, the first of which refuses connections
- **WHEN** `index.embed` is called with three texts
- **THEN** the second model SHALL return three vectors of one length, and the call SHALL record the first as `unreachable`

### Requirement: LLM-019 Embedding calls are private like any other
An embedding call to a model that is not `local` SHALL have its texts redacted as any workload's input is (RED-001 to RED-008), SHALL be logged in the egress log (LLM-009) with the input field `texts`, and SHALL count its input tokens towards costs and budgets (LLM-008). The `openai_compatible` kind SHALL send embedding calls to the `/embeddings` path of the base URL and report the vectors, tokens and duration; an answer with more or fewer vectors than texts SHALL be a provider error.

#### Scenario: LLM-019.a A cloud embedding call
- **GIVEN** `index.embed` set to `cloud_only` and a cloud embedding model on a local test server speaking the OpenAI embeddings API, priced at `0.02` per million input tokens
- **WHEN** `index.embed` is called with a text holding `NL91ABNA0417164300`
- **THEN** the server SHALL receive the text with a placeholder instead of the IBAN at the path `/v1/embeddings`, and the egress log SHALL show one entry with workload `index.embed`, field `texts`, the tokens, the cost and `ok`

#### Scenario: LLM-019.b Too few vectors
- **GIVEN** a local embedding server that answers two vectors for three texts
- **WHEN** `index.embed` is called with three texts
- **THEN** the call SHALL fail on that model with a provider error saying the answer held 2 vectors for 3 texts
