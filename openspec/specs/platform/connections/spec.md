# platform/connections Specification

## Purpose

Configured instances of adapters, starting with model endpoints: what each connection reaches, where it may run,
and how its credentials are kept, so every external host is one a user chose (constitution P1, P5, P14).

## Requirements

### Requirement: CON-001 AI services are added in Connections
An AI service SHALL hold a name, kind (`openai_compatible`, `anthropic` or `openrouter`), base URL, an optional key and its models (CON-021). A logged-in user SHALL add one in Connections (CFG-011) from a preset, by signing in (CON-017) or with a key (CON-018). A public host SHALL use `https`. A service, and its models, is on this computer when its host is loopback, a host-gateway name, an Ollama container of CON-013 or a private LAN host (WEB-002). Additions SHALL be audited.

#### Scenario: CON-001.a Adding a cloud model
- **WHEN** `online` is added of kind `openai_compatible` with base URL `https://llm.example.com/v1` and a key, and the server lists `small-1`
- **THEN** it SHALL be stored with its host `llm.example.com`, as `portable` and not on this computer, with the model `small-1`, and the audit log SHALL record the addition without the key

#### Scenario: CON-001.b Adding a local model on the host
- **WHEN** a user adds `laptop-ollama` of kind `openai_compatible` with base URL `http://host.containers.internal:11434/v1` and no key
- **THEN** it SHALL be stored as tied to this instance, and Connections SHALL show it as running on this computer

#### Scenario: CON-001.c Invalid connections are refused
- **WHEN** a service is submitted with an `http` URL on a public host, a duplicate name, or a price that is negative or not a number
- **THEN** it SHALL be refused and nothing SHALL be stored

#### Scenario: CON-001.d Adding Ollama in a container next to autodo
- **WHEN** a user adds `nas-ollama` of kind `openai_compatible` with base URL `http://ollama:11434/v1` and no key
- **THEN** it SHALL be stored as tied to this instance and on this computer, and an `http` URL on `ollama` SHALL NOT be refused

### Requirement: CON-002 Each connection declares its host
A connection SHALL talk only to the host of its base URL, or to the hosts and host suffixes it declares. Every request the connection's client makes to any other host, including a redirect target, SHALL be refused before any byte is sent to that host.

#### Scenario: CON-002.a Another host is refused
- **GIVEN** a connection declaring `llm.example.com`
- **WHEN** its client is asked to send a request to `other.example.net`
- **THEN** the request SHALL fail as refused, and a server listening as `other.example.net` SHALL receive nothing

#### Scenario: CON-002.b Redirects to another host are refused
- **GIVEN** a connection declaring `llm.example.com` whose server answers with a redirect to `other.example.net`
- **WHEN** the connection makes a call
- **THEN** the redirect SHALL NOT be followed and the call SHALL fail as refused

#### Scenario: CON-002.c Declared hosts are listed
- **GIVEN** connections declaring `llm.example.com` and `host.containers.internal`
- **WHEN** the connections are listed
- **THEN** each SHALL name its host

#### Scenario: CON-002.d A declared suffix
- **GIVEN** a connection declaring the suffix `.relay.example.com`
- **WHEN** its proxy is asked for `derp3.relay.example.com` and for `relay.example.com.other.example.net`
- **THEN** the first SHALL be tunnelled and the second refused

### Requirement: CON-003 Credentials are write-only
A credential (a model connection's API key, a mail connection's password) SHALL be stored only in the vault-encrypted database. After it is saved, no API answer, log line, audit entry, egress log entry, job run message or error message SHALL contain it. Changing a connection without giving a credential SHALL keep the stored credential.

#### Scenario: CON-003.a The key is never shown again
- **GIVEN** a connection saved with the key `sk-test-0123456789abcdef`
- **WHEN** a user opens every section of the Back office, and the provider answers a call with an error that echoes the request headers
- **THEN** no API answer, audit entry or egress log entry, nor the application log, SHALL contain `sk-test-0123456789abcdef`

#### Scenario: CON-003.b An empty key field keeps the key
- **WHEN** the connection is changed without a key
- **THEN** later calls SHALL still send the stored key

#### Scenario: CON-003.c A mail password is never shown again
- **GIVEN** a mail connection saved with the password `mail-test-pass-0123`, whose server refuses the login with a message that echoes the command
- **WHEN** a user adds and checks it, `mail-sweep` runs, and the user opens Today and every section of the Back office
- **THEN** no API answer, job run or audit entry, nor the application log, SHALL contain `mail-test-pass-0123`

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
Checking an AI service SHALL fetch its model list (CON-021) and, when one of its models is chosen, send one minimal request to that model, allowing an answer of normal length, and record whether it gave a usable answer, with the time taken or the reason, and the time of the check. An answer that is not valid (LLM-015) SHALL count as a failed test. The last result SHALL be kept, and Connections SHALL say `Fine` or `Needs you` from it.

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

### Requirement: CON-008 Mail connections are added in Connections
A user SHALL be able to add a mail connection in Connections: name, host, port, security (`starttls` or `tls`), user name, password and default area; sweeping Sent is on by default. The host MAY be loopback, a host-gateway name, a LAN host or a public host; it is the connection's declared host (MIN-001). A mail connection SHALL be tied to the instance that created it (CON-004). Changes SHALL be audited without the password, and removal SHALL keep the imported mail.

#### Scenario: CON-008.a Adding a mail connection
- **WHEN** a user adds `home-mail` with host `127.0.0.1`, port `1143`, `starttls`, user `alex@example.com`, a password and default scope `Household`
- **THEN** Connections SHALL list it as a mailbox, it SHALL be tied to this instance, and the audit log SHALL record the addition without the password

#### Scenario: CON-008.b Invalid mail connections are refused
- **WHEN** a user submits a mail connection whose host is empty or holds a scheme or path such as `imaps://imap.example.com/`, whose port is `0` or `70000`, with an empty user name, without a password, or with a duplicate name
- **THEN** it SHALL be refused and nothing SHALL be stored

#### Scenario: CON-008.c Removing keeps the mail
- **GIVEN** a mail connection with 3 imported mails
- **WHEN** a user removes it
- **THEN** `mail-sweep` SHALL no longer sweep it, and the 3 mails SHALL be kept

#### Scenario: CON-008.d Sent is swept by default
- **GIVEN** a test IMAP server with a mailbox `Sent` with the attribute `\Sent`
- **WHEN** a user adds a mail connection to it without touching the Sent choice, and `mail-sweep` runs
- **THEN** the connection SHALL sweep `INBOX` and `Sent`

### Requirement: CON-009 The server certificate is trusted explicitly
A mail connection SHALL log in only over TLS. A certificate that does not validate against the public CAs for the host SHALL be used only after its SHA-256 fingerprint is trusted; the fingerprint SHALL then be matched exactly, whatever names the certificate holds. Any other certificate SHALL be refused before the login, as `certificate changed`, until trusted. Trusting SHALL be audited.

#### Scenario: CON-009.a Trusting a self-signed certificate
- **GIVEN** a test IMAP server with a self-signed certificate issued for `127.0.0.1` only
- **WHEN** the new connection is checked and the fingerprint it reports is trusted
- **THEN** the next check SHALL log in and report `reachable`, and the audit log SHALL record who trusted which fingerprint

#### Scenario: CON-009.b A changed certificate is refused
- **GIVEN** a connection that trusts one certificate, whose server now presents another
- **WHEN** a sweep or a test runs
- **THEN** no `LOGIN` SHALL reach the server, the connection SHALL report `certificate changed` with the new fingerprint, and it SHALL work again only after the new one is trusted

#### Scenario: CON-009.c No plain-text login
- **GIVEN** a server that does not offer `STARTTLS`
- **WHEN** a connection with security `starttls` is tested
- **THEN** the test SHALL fail with `server does not offer STARTTLS`, and no `LOGIN` SHALL reach the server

#### Scenario: CON-009.d A certificate that validates needs no trust step
- **GIVEN** a test IMAP server on `imap.example.com` whose certificate is issued for that name by a CA the instance trusts
- **WHEN** a new connection to it is checked
- **THEN** the check SHALL log in without asking to trust a fingerprint

### Requirement: CON-010 Testing a mail connection
Checking a mail connection SHALL connect, check the certificate (CON-009), log in, list the mailboxes and report: `reachable` with the time taken, the number of messages in `INBOX`, the sent mailbox it found and whether the server offers `MOVE`; or `not reachable`, `login failed` or `certificate changed` with a reason that names the cause. The last result SHALL be kept, and Connections SHALL say `Fine` or `Needs you` from it. A check SHALL change nothing on the server (MIN-001).

#### Scenario: CON-010.a A working connection
- **GIVEN** a test IMAP server with 4 messages in `INBOX`, a mailbox `Sent` with the attribute `\Sent`, and `MOVE` among its capabilities
- **WHEN** a user checks the connection
- **THEN** the result SHALL be `reachable` with the time taken, `4 messages in INBOX`, the sent mailbox `Sent` and `moves supported`

#### Scenario: CON-010.b Nothing listening
- **WHEN** a user checks a connection whose port refuses connections
- **THEN** the result SHALL be `not reachable`, and Connections SHALL say `Needs you`

#### Scenario: CON-010.c A wrong password
- **WHEN** a user checks a connection whose server refuses the login
- **THEN** the result SHALL be `login failed`, and Connections SHALL offer `Sign in again`

#### Scenario: CON-010.d A host name that is not found
- **WHEN** a user checks a connection to `bridge.invalid`, a name that does not resolve
- **THEN** the result SHALL be `not reachable` with a reason that names `bridge.invalid` and says it was not found

### Requirement: CON-011 Mail connection presets
Adding a mailbox SHALL offer the presets `Proton Bridge`, `Gmail` and `Other IMAP server`. A preset SHALL only fill in fields of the general form, including the mailbox action settings (CON-012). The `Proton Bridge` preset SHALL find its host as described in CON-013. Every field SHALL stay editable, and a connection SHALL behave the same with or without a preset.

#### Scenario: CON-011.a The Proton Bridge preset
- **GIVEN** a bridge-like test IMAP server answering on `127.0.0.1:1143`, and no other candidate answering
- **WHEN** a user chooses `Proton Bridge`
- **THEN** the form SHALL hold host `127.0.0.1`, port `1143` and `starttls`

#### Scenario: CON-011.b The Gmail preset
- **WHEN** a user chooses `Gmail`
- **THEN** the form SHALL hold host `imap.gmail.com`, port `993` and `tls`

#### Scenario: CON-011.c A preset only fills in the form
- **GIVEN** a connection added with the `Gmail` preset, whose host a user then changes to `imap.example.com`
- **WHEN** it is checked and swept
- **THEN** it SHALL connect only to `imap.example.com`, and its stored settings SHALL be the same as those of a connection typed in by hand with the same values

#### Scenario: CON-011.d Presets fill in the mailbox action settings
- **WHEN** the presets `Proton Bridge`, `Gmail` and `Other IMAP server` are read
- **THEN** they SHALL hold label mode `label mailboxes`, label prefix `Labels/` and completed folder `\Archive`; then `label mailboxes`, no prefix and `\All`; then port `993`, `tls`, `keywords` and `\Archive`; and `Tidy this mailbox` SHALL be off in each

#### Scenario: CON-011.e Bridge not answering
- **GIVEN** no candidate answers on port `1143`
- **WHEN** a user chooses `Proton Bridge`
- **THEN** the host field SHALL be empty

### Requirement: CON-012 Mailbox action settings
A mail connection SHALL hold: `Tidy this mailbox` (off by default), the label mode (`keywords`, `label mailboxes` or `off`), the label prefix and the completed folder (by the attribute `\Archive` or `\All`, or by name). Turning tidying on SHALL be refused unless the completed folder is found on the server, and SHALL be audited. The connection check SHALL report label support, the completed folder and `MOVE`.

#### Scenario: CON-012.a Tidying is off until turned on
- **GIVEN** a new mail connection
- **WHEN** a mail is triaged
- **THEN** no mailbox action SHALL be proposed or applied, and `Tidy this mailbox` SHALL be off

#### Scenario: CON-012.b Turning it on checks the server
- **GIVEN** a server with no mailbox that has the attribute `\Archive`
- **WHEN** `Tidy this mailbox` is turned on with the completed folder `\Archive`
- **THEN** it SHALL be refused naming the missing folder, and once the folder exists, turning it on SHALL succeed and be in the audit log

#### Scenario: CON-012.c The test reports what the server can do
- **GIVEN** a server with `MOVE` and `UIDPLUS`, a mailbox `Archive` with the attribute `\Archive`, and `PERMANENTFLAGS` without `\*`
- **WHEN** a connection with label mode `keywords` is checked
- **THEN** the result SHALL say `moves supported`, `completed folder: Archive`, and that this server can't keep labels as keywords

### Requirement: CON-013 Finding this computer from the container
A preset for a service on the computer running the container SHALL fill in the first candidate that answers within three seconds overall: `host.docker.internal`, `host.containers.internal`, the address requests to the app arrive from (unless the container's own) and `127.0.0.1` on the service's port, then its containers next to autodo: `bridge`, `proton-bridge`, `protonmail-bridge` on 143, or `ollama`, `autodo-ollama` on 11434. A bridge answers IMAP, a runtime HTTP.

#### Scenario: CON-013.a The address the UI is reached from
- **GIVEN** requests to the app that arrive from `169.254.73.254`, and a bridge-like test IMAP server that answers only at that address
- **WHEN** a user chooses the `Proton Bridge` preset
- **THEN** the form SHALL hold host `169.254.73.254`

#### Scenario: CON-013.b Model presets for this computer
- **GIVEN** a fake model runtime that answers HTTP on port `11434` only as `host.docker.internal`
- **WHEN** a user chooses the `Ollama on this computer` preset
- **THEN** the base URL SHALL be `http://host.docker.internal:11434/v1`

#### Scenario: CON-013.c A Bridge container next to autodo
- **GIVEN** a bridge-like test IMAP server that answers only as `bridge` on port `143`, which resolves to `172.19.0.2`
- **WHEN** a user chooses the `Proton Bridge` preset
- **THEN** the form SHALL hold host `bridge` and port `143`

#### Scenario: CON-013.d An Ollama container next to autodo
- **GIVEN** a fake model runtime that answers HTTP only as `ollama` on port `11434`, which resolves to `172.19.0.3`
- **WHEN** a user chooses the `Ollama` preset
- **THEN** the base URL SHALL be `http://ollama:11434/v1`

### Requirement: CON-014 Finding a host service stays local
The checks of CON-013 SHALL skip a candidate whose name resolves outside the WEB-002 ranges (loopback, private, link-local), and SHALL send no login and no credential.

#### Scenario: CON-014.a Only local candidates, no login
- **GIVEN** `host.docker.internal` resolves to `203.0.113.10`, and a test IMAP server answers on `127.0.0.1`
- **WHEN** a user chooses the `Proton Bridge` preset
- **THEN** no connection SHALL be opened to `203.0.113.10`, the form SHALL hold `127.0.0.1`, and the test server SHALL have received no IMAP command

### Requirement: CON-015 Embedding models
A model of an `openai_compatible` service SHALL be an embedding model when its service says so (CON-021) or a user marks it, used for searching by meaning. An embedding model SHALL be choosable only as the embedding model (LLM-021) and SHALL NOT answer other workloads. Its check (CON-005) SHALL embed one short text and report the vector length. A model of an `anthropic` service SHALL NOT be marked as an embedding model.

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

### Requirement: CON-021 AI services and their models
A user SHALL pick a model from the list its AI service reports, not type its id. The list SHALL be fetched when the service is added or checked, and when the picker opens with a list over a day old, from `GET /v1/models`, or `GET /api/v1/models` for OpenRouter and LM Studio, whose `embedding` models SHALL be marked so. Each model SHALL show its name, whether it is on this computer, and its price (CON-019). A chosen model missing from the list SHALL make its service say `Needs you`.

#### Scenario: CON-021.a The list comes from the service
- **GIVEN** a test server speaking the Anthropic models API that lists `model-a` and `model-b`
- **WHEN** a user adds it as an `anthropic` service with a key
- **THEN** the model picker SHALL offer `model-a` and `model-b`, and no field for a model id SHALL be shown

#### Scenario: CON-021.b LM Studio tells chat and embedding models apart
- **GIVEN** a fake LM Studio on this computer whose `/api/v1/models` lists `chat-7b` of type `llm` and `embed-small` of type `embedding`
- **WHEN** a user adds it from the `LM Studio on this computer` preset
- **THEN** `chat-7b` SHALL be offered as the model for all work and `embed-small` only for searching by meaning, both marked as on this computer

#### Scenario: CON-021.c A chosen model that went away
- **GIVEN** `ai.model` set to `model-b` of a service whose list no longer holds it
- **WHEN** a user checks the service
- **THEN** the service SHALL say `Needs you` with the one action `Choose another model`, and calls SHALL wait with the reason `no model reachable`

#### Scenario: CON-021.d A refused list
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

#### Scenario: CON-017.e Coming back from OpenRouter's own site
- **GIVEN** a logged-in user whose browser is on OpenRouter's site
- **WHEN** that site sends the browser to autodo's callback
- **THEN** autodo SHALL handle the callback without asking to log in again

### Requirement: CON-018 A guided key
For a service that has no sign-in autodo may use (`Anthropic`, `OpenAI`), adding it SHALL open a guide: a button that opens the provider's key page in a new tab, a sentence advising a monthly spend limit there, and the key field. A pasted key SHALL be checked at once by fetching the model list (CON-021), and only a key that lists at least one model SHALL be stored.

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

### Requirement: CON-022 A mailbox's web mail comes from its preset
A mail connection SHALL hold the web mail its preset gives it: `Proton Mail` for `Proton Bridge`, `Gmail` for `Gmail` and none for `Other IMAP server`. It SHALL NOT be a setting: changing a connection SHALL keep it. It SHALL only make the app show a link the user can follow (MTR-026); autodo SHALL make no request to the web mail.

#### Scenario: CON-022.a The presets fill it in
- **WHEN** mailboxes are added with the presets `Proton Bridge`, `Gmail` and `Other IMAP server`
- **THEN** their web mail SHALL be `Proton Mail`, `Gmail` and none

#### Scenario: CON-022.b Changing a mailbox keeps it
- **GIVEN** a mailbox added with the `Proton Bridge` preset
- **WHEN** a user changes its sign-in
- **THEN** its web mail SHALL still be `Proton Mail`, and neither its sheet nor the API SHALL offer a way to change it

### Requirement: CON-023 Bank connections in Connections
Connections SHALL have a Bank group listing each bank connection (SEB-002, SRB-001, ST2-001) with its accounts, their areas, its last fetch and, for Enable Banking, when its permission ends; and each account read only from statement files, with its latest statement's date. A connection SHALL offer Fetch now, Change and Remove.

#### Scenario: CON-023.a The Bank group
- **GIVEN** an Enable Banking connection `Fakebank` with two accounts fetched today at `03:10`, a Revolut Business connection, and an account read only from a statement of `2026-12-08`
- **WHEN** a user opens Connections
- **THEN** the Bank group SHALL list both connections with their accounts, areas and last fetch, `Fakebank`'s permission end, and the statement-file account with `8 December`

#### Scenario: CON-023.b The hosts are declared
- **WHEN** the connections are listed with an Enable Banking, a Revolut Business and a Trading 212 connection
- **THEN** they SHALL name `api.enablebanking.com`, `b2b.revolut.com` and `live.trading212.com`, and a request from any of them to another host SHALL be refused (CON-002)

### Requirement: CON-024 A bank connection that needs you
A bank connection SHALL say `Needs you` with the reason when its last fetch failed or was refused (LED-035), or its permission ends within 14 days or has ended (SEB-005). A difference (LED-040) SHALL NOT make it say so.

#### Scenario: CON-024.a A fetch that was refused
- **GIVEN** a connection whose last fetch was refused because the bank did not accept the permission, and one whose last fetch left a difference on an account
- **WHEN** a user opens Connections
- **THEN** the row of the first SHALL say `Needs you` with that reason, and the row of the second SHALL NOT say `Needs you`

### Requirement: CON-025 Choosing a bank
`Connect a bank` SHALL open one list of banks and brokers with a find field: Enable Banking's banks (SEB-002), Revolut Business (SRB-001) and Trading 212 (ST2-001) alike, without naming the service behind them, and for a bank not listed, how to give statement files. Choosing a bank SHALL go straight to signing in there, or to its key, with the Enable Banking setup (SEB-001) only the first time.

#### Scenario: CON-025.a One list of banks
- **GIVEN** a fake Enable Banking offering `Fakebank` and `Testbank` in `NL`
- **WHEN** a user opens Connect a bank
- **THEN** the list SHALL hold `Fakebank`, `Revolut Business`, `Testbank` and `Trading 212` in one list, and no row SHALL name Enable Banking

### Requirement: CON-026 Changing a key
`Change the key` on a connection with a key (SRB-001, ST2-001) SHALL check the new key like the first one and put it in the place of the old one, keeping the connection, its accounts and their areas. A key of another account SHALL be refused, and the old key SHALL stay.

#### Scenario: CON-026.a A new key
- **GIVEN** a Revolut Business and a Trading 212 connection, each with an area picked, whose keys are refused since today
- **WHEN** a user gives each connection a new key of the same account, and then a Trading 212 key of another account
- **THEN** there SHALL still be two connections with the same accounts and areas, the next fetch SHALL work with the new keys, and the last key SHALL be refused as belonging to another account
