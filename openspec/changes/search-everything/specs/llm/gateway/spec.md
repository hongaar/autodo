## ADDED Requirements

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
An embedding call to a model that is not `local` SHALL have its texts redacted as any workload's input is (RED-001 to RED-006), SHALL be logged in the egress log (LLM-009) with the input field `texts`, and SHALL count its input tokens towards costs and budgets (LLM-008). The `openai_compatible` kind SHALL send embedding calls to the `/embeddings` path of the base URL and report the vectors, tokens and duration; an answer with more or fewer vectors than texts SHALL be a provider error.

#### Scenario: LLM-019.a A cloud embedding call
- **GIVEN** `index.embed` set to `cloud_only` and a cloud embedding model on a local test server speaking the OpenAI embeddings API, priced at `0.02` per million input tokens
- **WHEN** `index.embed` is called with a text holding `NL91ABNA0417164300`
- **THEN** the server SHALL receive the text with a placeholder instead of the IBAN at the path `/v1/embeddings`, and the egress log SHALL show one entry with workload `index.embed`, field `texts`, the tokens, the cost and `ok`

#### Scenario: LLM-019.b Too few vectors
- **GIVEN** a local embedding server that answers two vectors for three texts
- **WHEN** `index.embed` is called with three texts
- **THEN** the call SHALL fail on that model with a provider error saying the answer held 2 vectors for 3 texts

## MODIFIED Requirements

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

