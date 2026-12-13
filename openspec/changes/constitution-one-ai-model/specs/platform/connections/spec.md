## ADDED Requirements

### Requirement: CON-016 AI services and their models
A user SHALL pick a model from the list its AI service reports, not type its id. The list SHALL be fetched when the service is added or checked, and when the picker opens with a list over a day old, from `GET /v1/models`, or `GET /api/v1/models` for OpenRouter and LM Studio, whose `embedding` models SHALL be marked so. Each model SHALL show its name, whether it is on this computer, and its price (CON-019). A chosen model missing from the list SHALL make its service say `Needs you`.

#### Scenario: CON-016.a The list comes from the service
- **GIVEN** a test server speaking the Anthropic models API that lists `model-a` and `model-b`
- **WHEN** a user adds it as an `anthropic` service with a key
- **THEN** the model picker SHALL offer `model-a` and `model-b`, and no field for a model id SHALL be shown

#### Scenario: CON-016.b LM Studio tells chat and embedding models apart
- **GIVEN** a fake LM Studio on this computer whose `/api/v1/models` lists `chat-7b` of type `llm` and `embed-small` of type `embedding`
- **WHEN** a user adds it from the `LM Studio on this computer` preset
- **THEN** `chat-7b` SHALL be offered as the model for all work and `embed-small` only for searching by meaning, both marked as on this computer

#### Scenario: CON-016.c A chosen model that went away
- **GIVEN** `ai.model` set to `model-b` of a service whose list no longer holds it
- **WHEN** a user checks the service
- **THEN** the service SHALL say `Needs you` with the one action `Choose another model`, and calls SHALL wait with the reason `no model reachable`

#### Scenario: CON-016.d A refused list
- **GIVEN** a test server that answers the model list with HTTP 401
- **WHEN** a user adds it with a key
- **THEN** nothing SHALL be stored, and the form SHALL say next to the key that the service refused it

### Requirement: CON-017 Signing in with OpenRouter
A user SHALL be able to connect OpenRouter by signing in: autodo SHALL open OpenRouter's sign-in page in a new tab with a PKCE (S256) challenge and a callback to autodo's own address, then exchange the code and its verifier for a key at `openrouter.ai`, stored as a credential (CON-003). When the browser cannot come back, the user SHALL be able to paste the code OpenRouter shows. A code SHALL be used once, only with its own sign-in's verifier.

#### Scenario: CON-017.a Signing in
- **GIVEN** a fake OpenRouter that approves the sign-in and answers the code exchange with a key and a model list
- **WHEN** a user presses `Sign in with OpenRouter` and the fake service calls back with the code
- **THEN** the fake service SHALL have received the code with the verifier that matches the challenge, an `openrouter` service SHALL be stored with the key, and its models SHALL be offered with their prices

#### Scenario: CON-017.b Pasting the code
- **GIVEN** a sign-in started from autodo and the same fake OpenRouter
- **WHEN** the user pastes the code shown on the fake service's page
- **THEN** the same exchange SHALL happen and the service SHALL be stored

#### Scenario: CON-017.c A callback autodo did not ask for
- **WHEN** autodo's callback is opened with a code and a `state` that no sign-in of this instance started
- **THEN** no exchange SHALL be made, nothing SHALL be stored, and the page SHALL say the sign-in has to start again

#### Scenario: CON-017.d The key stays hidden
- **GIVEN** an OpenRouter service connected by signing in with the key `sk-or-test-0123456789`
- **WHEN** a user opens every section of the Back office
- **THEN** no API answer, audit entry or log line SHALL contain `sk-or-test-0123456789`

### Requirement: CON-018 A guided key
For a service that has no sign-in autodo may use (`Anthropic`, `OpenAI`), adding it SHALL open a guide: a button that opens the provider's key page in a new tab, a sentence advising a monthly spend limit there, and the key field. A pasted key SHALL be checked at once by fetching the model list (CON-016), and only a key that lists at least one model SHALL be stored.

#### Scenario: CON-018.a The guide for Anthropic
- **WHEN** a user presses `Add an AI service` and picks `Anthropic`
- **THEN** the sheet SHALL show a button that opens `https://platform.claude.com/settings/keys`, the advice to set a monthly spend limit, and one field for the key

#### Scenario: CON-018.b A key that works
- **GIVEN** a test server standing in for Anthropic that lists one model for the key `sk-ant-test-0123`
- **WHEN** the user pastes `sk-ant-test-0123`
- **THEN** the service SHALL be stored with its model, and the sheet SHALL go on to the model picker

#### Scenario: CON-018.c A service with no sign-in offers none
- **WHEN** the sheet for `Anthropic` is open
- **THEN** it SHALL NOT offer a sign-in with a Claude account

### Requirement: CON-019 Prices
Each model SHALL have a price per million input and output tokens, taken from the first of: a price the user typed, the price in the service's model list (OpenRouter), the price list shipped with the release (by service kind and model id, with the date it was checked), free for a model on this computer, else unknown. Connections SHALL say where the price came from. A model with an unknown price SHALL be usable, its calls recorded with no cost.

#### Scenario: CON-019.a The shipped price list
- **GIVEN** the shipped price list holding `anthropic` `model-a` at `1.00` and `5.00`, checked `2026-12-01`
- **WHEN** a user picks `model-a` of an `anthropic` service
- **THEN** the model SHALL be priced `1.00` and `5.00` per million tokens, said to come from the price list of `2026-12-01`

#### Scenario: CON-019.b The service's own price
- **GIVEN** a fake OpenRouter whose model list prices `vendor/model-x` at `0.0000002` and `0.0000008` per token
- **WHEN** the models are listed
- **THEN** `vendor/model-x` SHALL be priced `0.20` and `0.80` per million tokens, said to come from OpenRouter

#### Scenario: CON-019.c A typed price wins
- **GIVEN** `model-a` priced from the shipped list
- **WHEN** a user types `1.10` and `5.50`
- **THEN** the next call's cost SHALL use `1.10` and `5.50`, and the audit log SHALL record the change

#### Scenario: CON-019.d On this computer is free
- **WHEN** a model of a service on `127.0.0.1` is listed
- **THEN** it SHALL be shown as free and its calls SHALL record cost `0`

### Requirement: CON-020 Editing and removing a service
The name, base URL, key and typed prices of a service of this instance or a portable one SHALL be changeable, and a user SHALL be able to remove it in Connections. Removing the service of a chosen model SHALL leave `ai.model` or `ai.embedding_model` naming nothing. Removing a service SHALL keep its egress log entries under its name. Every edit and removal SHALL be recorded in the audit log.

#### Scenario: CON-020.a Changing the key
- **GIVEN** a service whose key was refused
- **WHEN** a user gives a new key that lists models
- **THEN** the next call SHALL send the new key, the service SHALL say `Fine`, and the audit log SHALL record the change without either key

#### Scenario: CON-020.b Removing keeps the history
- **GIVEN** a service whose model is chosen, with entries in the egress log
- **WHEN** a user removes it
- **THEN** `ai.model` SHALL name nothing, calls SHALL wait with the reason `no model chosen`, and the egress log SHALL still hold its entries under its name marked `removed`

## MODIFIED Requirements

### Requirement: CON-001 AI services are added in Connections
An AI service SHALL hold a name, kind (`openai_compatible`, `anthropic` or `openrouter`), base URL, an optional key and its models (CON-016). A logged-in user SHALL add one in Connections (CFG-011) from a preset, by signing in (CON-017) or with a key (CON-018). A public host SHALL use `https`. A service, and its models, is on this computer when its host is loopback, a host-gateway name or a private LAN host (WEB-002's ranges). Additions SHALL be audited.

#### Scenario: CON-001.a Adding a cloud model
- **WHEN** `online` is added of kind `openai_compatible` with base URL `https://llm.example.com/v1` and a key, and the server lists `small-1`
- **THEN** it SHALL be stored with its host `llm.example.com`, as `portable` and not on this computer, with the model `small-1`, and the audit log SHALL record the addition without the key

#### Scenario: CON-001.b Adding a local model on the host
- **WHEN** a user adds `laptop-ollama` of kind `openai_compatible` with base URL `http://host.containers.internal:11434/v1` and no key
- **THEN** it SHALL be stored as tied to this instance, and Connections SHALL show it as running on this computer

#### Scenario: CON-001.c Invalid connections are refused
- **WHEN** a service is submitted with an `http` URL on a public host, a duplicate name, or a price that is negative or not a number
- **THEN** it SHALL be refused and nothing SHALL be stored

### Requirement: CON-004 Bindings
An online service SHALL be portable. A service on this computer SHALL be tied to the instance that created it. A tied service of another instance SHALL be `not reachable here`, keep its history, SHALL NOT be checked, changed or called on this instance, and MAY be removed.

#### Scenario: CON-004.a Tied connection on another instance
- **GIVEN** the database holds a service on this computer created by another instance, whose model is chosen
- **WHEN** a user on this instance opens Connections and a workload is called
- **THEN** the service SHALL say `Needs you` with the action `Choose another model`, and the call SHALL wait with the reason `no model reachable`

#### Scenario: CON-004.b Portable connection on any instance
- **GIVEN** the database holds an online service created by another instance, whose model is chosen
- **WHEN** a workload is called on this instance
- **THEN** the model SHALL receive the call

### Requirement: CON-005 Testing a connection
Checking an AI service SHALL fetch its model list (CON-016) and, when one of its models is chosen, send one minimal request to that model, allowing an answer of normal length, and record whether it gave a usable answer, with the time taken or the reason, and the time of the check. An answer that is not valid (LLM-015) SHALL count as a failed test. The last result SHALL be kept, and Connections SHALL say `Fine` or `Needs you` from it.

#### Scenario: CON-005.a A reachable model
- **WHEN** a user checks a connection whose server answers
- **THEN** the result SHALL be `reachable` with the time taken and the time of the check, and Connections SHALL say `Fine`

#### Scenario: CON-005.b An unreachable model
- **WHEN** a user checks a connection whose host refuses connections
- **THEN** the result SHALL be `not reachable` with the error, without the API key, and Connections SHALL say `Needs you`

#### Scenario: CON-005.c A wrong address that answers
- **GIVEN** a local connection whose server answers HTTP 200 with an error object and no model output
- **WHEN** a user checks it
- **THEN** the result SHALL be `not reachable` with a reason suggesting an address that ends in `/v1`

#### Scenario: CON-005.d An answer that is not usable
- **GIVEN** a connection whose model answers, but stops at the output limit
- **WHEN** a user checks it
- **THEN** the check SHALL fail with the reason `cut off at the output limit`

### Requirement: CON-015 Embedding models
A model of an `openai_compatible` service SHALL be an embedding model when its service says so (CON-016) or a user marks it, used for searching by meaning. An embedding model SHALL be choosable only as the embedding model (LLM-021) and SHALL NOT answer other workloads. Its check (CON-005) SHALL embed one short text and report the vector length. A model of an `anthropic` service SHALL NOT be marked as an embedding model.

#### Scenario: CON-015.a Adding a local embedding model
- **WHEN** the model `embed-local` of the service `laptop` (base URL `http://host.containers.internal:11434/v1`) is marked as an embedding model and checked against a server that answers vectors of length 768
- **THEN** it SHALL be stored as an embedding model on this computer, and the check SHALL report `reachable` and the vector length `768`

#### Scenario: CON-015.b Anthropic cannot embed
- **WHEN** a user marks a model of an `anthropic` service as an embedding model
- **THEN** it SHALL be refused, and nothing SHALL change

#### Scenario: CON-015.c Not offered in chat
- **GIVEN** `ai.model` set to `local-chat` and `ai.embedding_model` set to `laptop-embed`
- **WHEN** a user asks a question in Find
- **THEN** the answer SHALL be made by `local-chat`, and `laptop-embed` SHALL get no chat request

## RENAMED Requirements

- FROM: `### Requirement: CON-001 Model connections are added in Connections`
- TO: `### Requirement: CON-001 AI services are added in Connections`

## REMOVED Requirements

### Requirement: CON-006 Editing and removing a connection
**Reason**: A connection is now an AI service without a class; editing and removing it is CON-020.
**Migration**: None.

### Requirement: CON-007 Switching a model off
**Reason**: Only the chosen model is called, so a model that is not chosen is already off.
**Migration**: The `enabled` column is dropped.
