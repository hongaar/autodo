## MODIFIED Requirements

### Requirement: LLM-001 Workloads are declared
Every model call SHALL name a declared workload. A declaration SHALL give a name, a description, an input JSON schema, an output JSON schema with a `confidence` between 0 and 1, a redaction profile (RED-004), whether tool calls are needed, a typical context size, a minimum quality and a default policy. A call to an undeclared workload, or with input that fails the input schema, SHALL be refused before any model is called.

#### Scenario: LLM-001.a Declared workloads are listed
- **WHEN** the workloads are listed
- **THEN** `redact.entities` SHALL be there with its description, profile, context size, minimum quality and current policy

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
- **WHEN** a user sets `ai.mode` to `cloud_only`
- **THEN** `redact.entities` SHALL still be `local_only`, and only a `local` model SHALL receive its calls

#### Scenario: LLM-002.b A user changes the policy
- **GIVEN** defaults with cloud start class `cloud_large`
- **WHEN** a user sets the mode of a workload to `cloud_only`
- **THEN** the next call SHALL go to a `cloud_large` model, and the audit log SHALL record the old and new mode

#### Scenario: LLM-002.c Invalid policies are refused
- **WHEN** a user sets the mode `everywhere` for a workload, `ai.threshold` to `1.5` or a negative `ai.monthly_limit`
- **THEN** it SHALL be refused and nothing SHALL change

### Requirement: LLM-006 Work waits when nothing allowed is reachable
When the policy, the bindings, reachability, the budget (LLM-008) or `without_local_redaction` (LLM-007) leave no model to try, the call SHALL return `waiting` with its reason (`no model reachable`, `no local redaction` or `budget reached`), and nothing SHALL be sent to any provider for it. The caller decides when to try again. Per workload, how many calls waited in the last 7 days and the most recent reason SHALL be kept.

#### Scenario: LLM-006.a Nothing reachable
- **GIVEN** a `local_first` workload and no reachable model
- **WHEN** the workload is called
- **THEN** the call SHALL return `waiting` with the reason `no model reachable`

#### Scenario: LLM-006.b Waiting is visible
- **GIVEN** three calls of a workload that waited today for `no local redaction`
- **WHEN** the waiting of that workload is read
- **THEN** it SHALL be `3 waiting in the last 7 days` with the reason `no local redaction`

### Requirement: LLM-007 Without local redaction: send or wait
When a call with the entities profile would go to a cloud model and no entity redaction ran (RED-003), the setting `ai.without_local_masking` (`without_local_redaction`) SHALL decide. With `send`, the call SHALL go out with the pattern rules only (RED-001) and its egress log entry SHALL say `entities not redacted`. With `wait`, the call SHALL wait with the reason `no local redaction`, explaining what failed and what to do. It SHALL apply only while `ai.hide_names` (RED-004) is on.

#### Scenario: LLM-007.a `send` goes out with the pattern rules only
- **GIVEN** defaults with *Hide names first* on and `without_local_redaction: send`, no reachable local model and a reachable cloud model
- **WHEN** a workload is called with input holding `Jan Jansen` and `NL91ABNA0417164300`
- **THEN** the cloud model SHALL receive `Jan Jansen` and a placeholder instead of the IBAN, and the egress log entry SHALL say `entities not redacted`

#### Scenario: LLM-007.b `wait` holds the call
- **GIVEN** the same situation with `without_local_redaction: wait`
- **WHEN** the workload is called
- **THEN** the cloud model SHALL receive nothing and the call SHALL wait with the reason `no local redaction`

#### Scenario: LLM-007.c The setting is visible
- **WHEN** a user sets `ai.hide_names` off
- **THEN** `ai.without_local_masking` SHALL no longer decide any call

#### Scenario: LLM-007.d The waiting reason explains itself
- **GIVEN** `without_local_redaction: wait`, a cloud model, and a local model `laptop` whose entity answer stops at the output limit
- **WHEN** a workload is called that would go to the cloud model
- **THEN** the call SHALL wait with the reason `no local redaction`, naming `laptop` and `cut off at the output limit`, and nothing SHALL be sent to the cloud

### Requirement: LLM-008 Costs and monthly budgets
A call to a priced model SHALL record its cost: tokens times their price per million, summed and rounded up to a whole micro-unit, in integers only. Prices and budgets SHALL share one currency, the setting `ai.currency` (default `USD`). The setting `ai.monthly_limit` MAY hold one monthly budget for all workloads together. Once their cost this calendar month (UTC) reaches it, cloud models SHALL NOT be candidates. Privacy (CFG-012) SHALL show this month's cost against the budget.

#### Scenario: LLM-008.a Cost arithmetic
- **GIVEN** a model priced at `0.15` per million input tokens and `0.60` per million output tokens
- **WHEN** a call uses 1,234 input tokens and 567 output tokens
- **THEN** its recorded cost SHALL be `526` micro-units (`0.000526`)

#### Scenario: LLM-008.b A reached budget keeps work off the cloud
- **GIVEN** a budget of `1.00` in the defaults, `0.50` spent this month by one workload and `0.50` by another, a `local_first` workload whose local model answers with low confidence, and a reachable cloud model
- **WHEN** the workload is called
- **THEN** the cloud model SHALL receive nothing and the result SHALL be the local answer marked `low confidence`; under `cloud_only` the call SHALL wait with the reason `budget reached`

### Requirement: LLM-009 Egress log
Every request sent to a model that is not `local` SHALL be logged, whatever its outcome, with: time, actor, instance, connection and host, model id, workload, names of the input fields sent, SHA-256 of the request body sent, tokens, cost, duration, outcome, whether entities were redacted, and how many values were replaced by placeholders before sending. No input or output text SHALL be stored. Privacy (CFG-012) SHALL list the latest entries, newest first.

#### Scenario: LLM-009.a A cloud call is logged
- **WHEN** a workload sends the input fields `subject` and `body` to `cloud-small` and gets an answer
- **THEN** the egress log SHALL hold one entry naming `cloud-small`, its host, the model id, the workload, the fields `subject, body`, the SHA-256 of the body sent, the tokens, the cost, the duration and `ok`

#### Scenario: LLM-009.b No payloads are kept
- **GIVEN** a cloud call whose input held the text `synthetic-marker-7f3a`
- **WHEN** the database and every answer of Privacy are searched for `synthetic-marker-7f3a`
- **THEN** it SHALL NOT be found

#### Scenario: LLM-009.c Local calls are not egress
- **WHEN** a workload is answered by a `local` model only
- **THEN** the egress log SHALL have no entry for it, while its measurements SHALL still be recorded (MSC-001)

#### Scenario: LLM-009.d The count of masked values
- **GIVEN** an input holding two different IBANs
- **WHEN** a workload sends it to a cloud model
- **THEN** the egress log entry SHALL record 2 masked values, and neither IBAN

### Requirement: LLM-012 Escalation pauses while the local model agrees with the user
Each `local_first` workload SHALL have a graduation setting: on (default) or off, a window N (default `50`) and a rate X (default `0.90`). While on and at least a share X of the last N outcomes (MSC-006) on its local answers are `agree`, a schema-valid local answer SHALL be accepted whatever its confidence; invalid output SHALL still escalate. Each start and end SHALL be audited with actor `assistant`.

#### Scenario: LLM-012.a Escalation pauses
- **GIVEN** a `local_first` workload with threshold `0.8`, N `50` and X `0.90`, and 46 `agree` among the last 50 outcomes on local answers
- **WHEN** the local model answers validly with confidence `0.55`
- **THEN** that answer SHALL be accepted without escalation, with escalation paused at a share of `92%`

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

### Requirement: LLM-016 Defaults
The defaults of every policy field and *Hide names first* (RED-004) SHALL be the `ai.*` settings of the store
(SET-011). They SHALL start as `local_first`, threshold `0.70`, *Hide names first* on,
`wait`, judge rate `0.05`, thinking off (LLM-017) and no budget. Every workload but a locked or embedding one
(LLM-018) SHALL use the defaults, except for a mode a user set on it (LLM-002). Changes SHALL be validated and
audited.

#### Scenario: LLM-016.a The defaults apply to every task
- **GIVEN** a workload `example.a` without its own mode, `example.b` set to `local_only`, and reachable local and
  `cloud_small` models
- **WHEN** a user sets `ai.mode` to `cloud_only` with cloud start class `cloud_small`
- **THEN** the next call of `example.a` SHALL go to the `cloud_small` model, and `example.b` SHALL still reach
  only the local model

#### Scenario: LLM-016.b A task goes back to the defaults
- **GIVEN** the settings of LLM-016.a
- **WHEN** a user sets the mode of `example.b` back to the defaults
- **THEN** the next call of `example.b` SHALL go to the `cloud_small` model, and the audit log SHALL record the
  change

#### Scenario: LLM-016.c Recommended defaults before the first save
- **GIVEN** a workload declared `local_only` with threshold `0.9`, and no AI setting changed
- **WHEN** the workload is called
- **THEN** `ai.mode` SHALL read `local_first` and `ai.threshold` `0.70`, and the call SHALL be routed
  `local_first` with threshold `0.70`

#### Scenario: LLM-016.d Invalid defaults are refused
- **WHEN** a user sets `ai.mode` to nothing, or `ai.without_local_masking` to `later`
- **THEN** it SHALL be refused and the defaults SHALL NOT change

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
- **WHEN** a user sets `ai.thinking` on
- **THEN** the next call of a workload SHALL be sent with thinking on, and the audit log SHALL record the change

### Requirement: LLM-018 Embedding workloads
A workload MAY be declared as an embedding workload, whose input is a list of at most 64 texts and whose result is one vector per text, all from one model. Its candidates SHALL be the embedding connections (CON-015) its mode allows, in the order of LLM-003, with failover (LLM-005) and waiting (LLM-006), but without confidence, escalation, judging or eval runs. Its mode SHALL be its declared one until a user sets one. `index.embed` SHALL be declared `local_only`.

#### Scenario: LLM-018.a Embeddings stay local by default
- **GIVEN** saved defaults with `cloud_only`, a reachable cloud embedding model and no local embedding model
- **WHEN** `index.embed` is called
- **THEN** the cloud model SHALL receive nothing, the call SHALL wait with the reason `no model reachable`, and `index.embed` SHALL be `local_only`

#### Scenario: LLM-018.b Only embedding models embed
- **GIVEN** reachable local models `local-chat` and `local-embed`, the latter an embedding connection
- **WHEN** `index.embed` and then `chat.respond` are called
- **THEN** `local-embed` SHALL receive only the `index.embed` call and `local-chat` only the `chat.respond` call

#### Scenario: LLM-018.c One model for all texts of a call
- **GIVEN** two local embedding models, the first of which refuses connections
- **WHEN** `index.embed` is called with three texts
- **THEN** the second model SHALL return three vectors of one length, and the call SHALL record the first as `unreachable`

