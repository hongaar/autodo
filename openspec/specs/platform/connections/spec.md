# platform/connections Specification

## Purpose

Configured instances of adapters, starting with model endpoints: what each connection reaches, where it may run,
and how its credentials are kept, so every external host is one a user chose (constitution P1, P5, P14).

## Requirements

### Requirement: CON-001 Model connections are added in Connections
A model connection SHALL hold a name, provider kind (`openai_compatible` or `anthropic`), base URL, model id, class (`local`, `cloud_small` or `cloud_large`), an optional API key and optional prices per million input and output tokens. A logged-in user SHALL be able to add one in Connections (CFG-011), from a preset. A cloud model SHALL use `https` and a public host. A `local` model SHALL use a loopback, host-gateway or private LAN host (WEB-002's ranges). Additions SHALL be audited.

#### Scenario: CON-001.a Adding a cloud model
- **WHEN** `cloud-small` is added of kind `openai_compatible` with base URL `https://llm.example.com/v1`, model `small-1`, class `cloud_small`, an API key and prices `0.15` and `0.60`
- **THEN** it SHALL be stored with its class, its prices, its host `llm.example.com` and `portable`, and the audit log SHALL record the addition without the key

#### Scenario: CON-001.b Adding a local model on the host
- **WHEN** a user adds `laptop-ollama` of kind `openai_compatible` with base URL `http://host.containers.internal:11434/v1`, model `small-local`, class `local` and no API key
- **THEN** it SHALL be stored as tied to this instance, and Connections SHALL show it as running on this computer

#### Scenario: CON-001.c Invalid connections are refused
- **WHEN** a cloud model is submitted with an `http` URL, a cloud model whose host is `192.168.1.20`, a `local` model whose host is `llm.example.com`, a duplicate name, an empty model id, or a price that is negative or not a number
- **THEN** it SHALL be refused and nothing SHALL be stored

### Requirement: CON-002 Each connection declares its host
A connection SHALL talk only to the host of its base URL. Every request the connection's client makes to any other host, including a redirect target, SHALL be refused before any byte is sent to that host.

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
A cloud model connection SHALL be portable. A `local` model connection SHALL be tied to the instance that created it. A tied connection of another instance SHALL be `not reachable here`, keep its history, SHALL NOT be checked, changed or used by the router on this instance, and MAY be removed.

#### Scenario: CON-004.a Tied connection on another instance
- **GIVEN** the database holds a `local` connection created by another instance
- **WHEN** a user on this instance opens Connections and a workload is routed
- **THEN** the connection SHALL say `Needs you` with no action, and the router SHALL NOT call it

#### Scenario: CON-004.b Portable connection on any instance
- **GIVEN** the database holds a cloud connection created by another instance
- **WHEN** a workload that allows cloud models is routed on this instance
- **THEN** the router SHALL be able to use it

### Requirement: CON-005 Testing a connection
Checking a model connection SHALL send one minimal request to the connection's model, allowing an answer of normal length, and record whether it gave a usable answer, with the time taken or the reason, and the time of the check. An answer that is not valid (LLM-015) SHALL count as a failed test. The last result SHALL be kept, and Connections SHALL say `Fine` or `Needs you` from it.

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

### Requirement: CON-006 Editing and removing a connection
Every field of a connection of this instance or a portable one SHALL be changeable, and a user SHALL be able to remove it in Connections. Removing a connection SHALL keep its egress log entries and scores, under its name. Every edit and removal SHALL be recorded in the audit log.

#### Scenario: CON-006.a Changing the class
- **WHEN** a connection's class is changed from `cloud_small` to `cloud_large`
- **THEN** the next routed call SHALL treat it as `cloud_large`, and the audit log SHALL record the change

#### Scenario: CON-006.b Removing keeps the history
- **GIVEN** a connection with entries in the egress log
- **WHEN** a user removes it
- **THEN** the router SHALL no longer use it, and the egress log SHALL still hold its entries under its name marked `removed`

### Requirement: CON-007 Switching a model off
A user SHALL be able to switch a model connection off and on again in Connections. A connection SHALL start on. While it is off, the router SHALL NOT use it (LLM-003) and it SHALL keep its settings, key, test result and history. Every switch SHALL be recorded in the audit log.

#### Scenario: CON-007.a A model that is off is not used
- **GIVEN** reachable models `local-test` (local) and `cloud-small` (`cloud_small`), and a `local_first` workload
- **WHEN** a user switches `local-test` off and the workload is called
- **THEN** `local-test` SHALL receive nothing, `cloud-small` SHALL answer, Connections SHALL show `local-test` as off, and the audit log SHALL record the switch

#### Scenario: CON-007.b Switching back on
- **GIVEN** `local-test` switched off
- **WHEN** a user switches it on and the workload of CON-007.a is called
- **THEN** `local-test` SHALL be tried first, with its earlier settings

#### Scenario: CON-007.c A model that is off is not offered in chat
- **GIVEN** `cloud-small` switched off and the policy `local_first` for `chat.respond`
- **WHEN** a user asks a question in Find
- **THEN** the answer SHALL be made by `local-test`, and no request SHALL reach `cloud-small`

### Requirement: CON-008 Mail connections are added in Connections
A user SHALL be able to add a mail connection in Connections: name, host, port, security (`starttls` or `tls`), user name, password and default area; sweeping Sent is off by default. The host MAY be loopback, a host-gateway name, a LAN host or a public host; it is the connection's declared host (MIN-001). A mail connection SHALL be tied to the instance that created it (CON-004). Changes SHALL be audited without the password, and removal SHALL keep the imported mail.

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
Checking a mail connection SHALL connect, check the certificate (CON-009), log in, list the mailboxes and report: `reachable` with the time taken, the number of messages in `INBOX`, the sent mailbox it found and whether the server offers `MOVE`; or `not reachable`, `login failed` or `certificate changed` with the reason. The last result SHALL be kept, and Connections SHALL say `Fine` or `Needs you` from it. A check SHALL change nothing on the server (MIN-001).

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
- **THEN** they SHALL hold label mode `label mailboxes`, label prefix `Labels/`, completed folder `\Archive` and folder prefix `Folders/`; then `label mailboxes`, no prefix and `\All`; then port `993`, `tls`, `keywords` and `\Archive`; and `Tidy this mailbox` SHALL be off in each

#### Scenario: CON-011.e Bridge not answering
- **GIVEN** no candidate answers on port `1143`
- **WHEN** a user chooses `Proton Bridge`
- **THEN** the host field SHALL be empty

### Requirement: CON-012 Mailbox action settings
A mail connection SHALL hold: `Tidy this mailbox` (off by default), the label mode (`keywords`, `label mailboxes` or `off`), the label prefix, the completed folder (by the attribute `\Archive` or `\All`, or by name), the folder prefix and the noise folder name (`Noise` by default). Turning tidying on SHALL be refused unless the completed folder is found on the server, and SHALL be audited. The connection check SHALL report label support, the completed folder and `MOVE`.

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
For a service on the computer that runs the container (a local mail bridge, Ollama, LM Studio), a preset SHALL fill in the first of these candidate hosts that answers on the service's port within three seconds overall: `host.docker.internal`, `host.containers.internal`, the address requests to the app arrive from (when it is not the container's own), and `127.0.0.1`. A mail bridge answers with an IMAP greeting, a model runtime with any HTTP response.

#### Scenario: CON-013.a The address the UI is reached from
- **GIVEN** requests to the app that arrive from `169.254.73.254`, and a bridge-like test IMAP server that answers only at that address
- **WHEN** a user chooses the `Proton Bridge` preset
- **THEN** the form SHALL hold host `169.254.73.254`

#### Scenario: CON-013.b Model presets for this computer
- **GIVEN** a fake model runtime that answers HTTP on port `11434` only as `host.docker.internal`
- **WHEN** a user chooses the `Ollama on this computer` preset
- **THEN** the base URL SHALL be `http://host.docker.internal:11434/v1`

### Requirement: CON-014 Finding a host service stays local
The checks of CON-013 SHALL skip a candidate whose name resolves outside the WEB-002 ranges (loopback, private, link-local), and SHALL send no login and no credential.

#### Scenario: CON-014.a Only local candidates, no login
- **GIVEN** `host.docker.internal` resolves to `203.0.113.10`, and a test IMAP server answers on `127.0.0.1`
- **WHEN** a user chooses the `Proton Bridge` preset
- **THEN** no connection SHALL be opened to `203.0.113.10`, the form SHALL hold `127.0.0.1`, and the test server SHALL have received no IMAP command

### Requirement: CON-015 Embedding models
An `openai_compatible` model connection SHALL be markable as an embedding model, used for searching by meaning. An embedding connection SHALL be a candidate only for embedding workloads (LLM-018) and SHALL NOT answer other workloads. Its check (CON-005) SHALL embed one short text and report the vector length. An `anthropic` connection SHALL NOT be marked as an embedding model.

#### Scenario: CON-015.a Adding a local embedding model
- **WHEN** `laptop-embed` is added of kind `openai_compatible` with base URL `http://host.containers.internal:11434/v1`, model `embed-local`, class `local`, marked as an embedding model, and checked against a server that answers vectors of length 768
- **THEN** it SHALL be stored as an embedding model tied to this instance, and the check SHALL report `reachable` and the vector length `768`

#### Scenario: CON-015.b Anthropic cannot embed
- **WHEN** an `anthropic` connection marked as an embedding model is added
- **THEN** it SHALL be refused, and nothing SHALL be stored

#### Scenario: CON-015.c Not offered in chat
- **GIVEN** `local-chat` and the embedding model `laptop-embed`
- **WHEN** a user asks a question in Find
- **THEN** the answer SHALL be made by `local-chat`, and `laptop-embed` SHALL get no chat request

### Requirement: CON-016 A mailbox's web mail
A mail connection SHALL hold the web mail where its mail can be opened: `Proton Mail`, `Gmail` or none. The presets SHALL fill it in: `Proton Mail` for `Proton Bridge`, `Gmail` for `Gmail` and none for `Other IMAP server`. A new mailbox SHALL take the one it is given, and a change to it SHALL be recorded in the audit log. It SHALL only make the app show a link the user can follow (MTR-026); autodo SHALL make no request to the web mail.

#### Scenario: CON-016.a The presets fill it in
- **WHEN** the presets `Proton Bridge`, `Gmail` and `Other IMAP server` are read
- **THEN** their web mail SHALL be `Proton Mail`, `Gmail` and none

#### Scenario: CON-016.b Changing it
- **GIVEN** a mail connection added with the `Other IMAP server` preset
- **WHEN** a user changes its web mail to `Proton Mail`
- **THEN** the connection SHALL keep `Proton Mail`, and the audit log SHALL record the change
