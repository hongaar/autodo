# platform/connections Specification

## Purpose

Configured instances of adapters, starting with model endpoints: what each connection reaches, where it may run,
and how its credentials are kept, so every external host is one a user chose (constitution P1, P5, P14).

## Requirements

### Requirement: CON-001 Model connections are added in the UI
A logged-in user SHALL be able to add a model connection on the connections page: name, provider kind (`openai_compatible` or `anthropic`), base URL, model id, class (`local`, `cloud_small` or `cloud_large`), an optional API key and optional prices per million input and output tokens. A cloud model SHALL use `https` and a public host. A `local` model SHALL use a loopback, host-gateway or private LAN host (WEB-002's ranges). Additions SHALL be audited.

#### Scenario: CON-001.a Adding a cloud model
- **WHEN** a user adds `cloud-small` of kind `openai_compatible` with base URL `https://llm.example.com/v1`, model `small-1`, class `cloud_small`, an API key and prices `0.15` and `0.60`
- **THEN** the connections page SHALL list it with its class, its host `llm.example.com` and `portable`, and the audit log SHALL record the addition without the key

#### Scenario: CON-001.b Adding a local model on the host
- **WHEN** a user adds `laptop-ollama` of kind `openai_compatible` with base URL `http://host.containers.internal:11434/v1`, model `small-local`, class `local` and no API key
- **THEN** the page SHALL list it as tied to this instance

#### Scenario: CON-001.c Invalid connections are refused
- **WHEN** a user submits a cloud model with an `http` URL, a cloud model whose host is `192.168.1.20`, a `local` model whose host is `llm.example.com`, a duplicate name, an empty model id, or a price that is negative or not a number
- **THEN** the page SHALL name the problem and nothing SHALL be stored

### Requirement: CON-002 Each connection declares its host
A connection SHALL talk only to the host of its base URL. Every request the connection's client makes to any other host, including a redirect target, SHALL be refused before any byte is sent to that host. The connections page SHALL list the declared host of every connection.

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
- **WHEN** a user opens the connections page
- **THEN** both hosts SHALL be listed, each with its connection

### Requirement: CON-003 Credentials are write-only
A credential (a model connection's API key, a mail connection's password) SHALL be stored only in the vault-encrypted database. After it is saved, no page, log line, audit entry, egress log entry, job run message or error message SHALL contain it. Leaving the credential field empty when editing SHALL keep the stored credential.

#### Scenario: CON-003.a The key is never shown again
- **GIVEN** a connection saved with the key `sk-test-0123456789abcdef`
- **WHEN** a user opens its edit form, the connections page, the audit log and the egress log, and the provider answers a call with an error that echoes the request headers
- **THEN** none of those pages, nor the application log, SHALL contain `sk-test-0123456789abcdef`, and the edit form SHALL say that a key is set

#### Scenario: CON-003.b An empty key field keeps the key
- **WHEN** a user edits the connection's price and submits the form with an empty key field
- **THEN** later calls SHALL still send the stored key

#### Scenario: CON-003.c A mail password is never shown again
- **GIVEN** a mail connection saved with the password `mail-test-pass-0123`, whose server refuses the login with a message that echoes the command
- **WHEN** a user tests it, `mail-sweep` runs, and the user opens the edit form, the connections page, the health page, the job runs and the audit log
- **THEN** none of those pages, nor the application log, SHALL contain `mail-test-pass-0123`, and the edit form SHALL say that a password is set

### Requirement: CON-004 Bindings
A cloud model connection SHALL be portable. A `local` model connection SHALL be tied to the instance that created it. A tied connection of another instance SHALL be shown as `not reachable here` with its history, SHALL NOT be tested, edited or used by the router on this instance, and MAY be removed after confirmation.

#### Scenario: CON-004.a Tied connection on another instance
- **GIVEN** the database holds a `local` connection created by another instance
- **WHEN** a user on this instance opens the connections page and a workload is routed
- **THEN** the connection SHALL be shown as `not reachable here` without test or edit actions, and the router SHALL NOT call it

#### Scenario: CON-004.b Portable connection on any instance
- **GIVEN** the database holds a cloud connection created by another instance
- **WHEN** a workload that allows cloud models is routed on this instance
- **THEN** the router SHALL be able to use it

### Requirement: CON-005 Testing a connection
A `Test` action SHALL send one minimal request to the connection's model, allowing an answer of normal length, and show whether it gave a usable answer, with the time taken or the reason, and the time of the test. An answer that is not valid (LLM-015) SHALL count as a failed test. The last result SHALL be kept and shown on the connections page.

#### Scenario: CON-005.a A reachable model
- **WHEN** a user tests a connection whose server answers
- **THEN** the page SHALL show `reachable` with the time taken and the time of the test

#### Scenario: CON-005.b An unreachable model
- **WHEN** a user tests a connection whose host refuses connections
- **THEN** the page SHALL show `not reachable` with the error, without the API key

#### Scenario: CON-005.c A wrong address that answers
- **GIVEN** a local connection whose server answers HTTP 200 with an error object and no model output
- **WHEN** a user tests it
- **THEN** the page SHALL show `not reachable` with a message suggesting an address that ends in `/v1`

#### Scenario: CON-005.d An answer that is not usable
- **GIVEN** a connection whose model answers, but stops at the output limit
- **WHEN** a user tests it
- **THEN** the test SHALL fail and the page SHALL show `cut off at the output limit`

### Requirement: CON-006 Editing and removing a connection
A user SHALL be able to edit every field of a connection of this instance or a portable one, and to remove it after confirmation. Removing a connection SHALL keep its egress log entries and scores, shown under its name. Every edit and removal SHALL be recorded in the audit log.

#### Scenario: CON-006.a Changing the class
- **WHEN** a user changes a connection's class from `cloud_small` to `cloud_large`
- **THEN** the next routed call SHALL treat it as `cloud_large`, and the audit log SHALL record the change

#### Scenario: CON-006.b Removing keeps the history
- **GIVEN** a connection with entries in the egress log
- **WHEN** a user confirms its removal
- **THEN** the router SHALL no longer use it, and the egress log and scoreboard SHALL still show its entries under its name marked `removed`

### Requirement: CON-007 Switching a model off
A user SHALL be able to switch a model connection off and on again on the connections page. A connection SHALL start on. While it is off, the router SHALL NOT use it (LLM-003), a conversation SHALL NOT offer it (CHT-012), and it SHALL keep its settings, key, test result and history. Every switch SHALL be recorded in the audit log.

#### Scenario: CON-007.a A model that is off is not used
- **GIVEN** reachable models `local-test` (local) and `cloud-small` (`cloud_small`), and a `local_first` workload
- **WHEN** a user switches `local-test` off and the workload is called
- **THEN** `local-test` SHALL receive nothing, `cloud-small` SHALL answer, the connections page SHALL show `local-test` as off, and the audit log SHALL record the switch

#### Scenario: CON-007.b Switching back on
- **GIVEN** `local-test` switched off
- **WHEN** a user switches it on and the workload of CON-007.a is called
- **THEN** `local-test` SHALL be tried first, with its earlier settings

#### Scenario: CON-007.c A model that is off is not offered in chat
- **GIVEN** `cloud-small` switched off and the policy `local_first` for `chat.respond`
- **WHEN** a user opens the model choice of a conversation
- **THEN** it SHALL offer Auto and `local-test`, and SHALL NOT offer `cloud-small`

### Requirement: CON-008 Mail connections are added in the UI
A user SHALL be able to add a mail connection on the connections page: name, host, port, security (`starttls` or `tls`), user name, password, default scope, and sweeping Sent (off by default). The host MAY be loopback, a host-gateway name, a LAN host or a public host; it is the connection's declared host (MIN-001). A mail connection SHALL be tied to the instance that created it (CON-004). Changes SHALL be audited without the password, and removal SHALL keep the imported mail.

#### Scenario: CON-008.a Adding a mail connection
- **WHEN** a user adds `home-mail` with host `127.0.0.1`, port `1143`, `starttls`, user `alex@example.com`, a password and default scope `Household`
- **THEN** the connections page SHALL list it as a mail connection with its host and port, tied to this instance, and the audit log SHALL record the addition without the password

#### Scenario: CON-008.b Invalid mail connections are refused
- **WHEN** a user submits a mail connection whose host is empty or holds a scheme or path such as `imaps://imap.example.com/`, whose port is `0` or `70000`, with an empty user name, without a password, without a default scope, or with a duplicate name
- **THEN** the page SHALL name the problem and nothing SHALL be stored

#### Scenario: CON-008.c Removing keeps the mail
- **GIVEN** a mail connection with 3 imported mails
- **WHEN** a user confirms its removal
- **THEN** `mail-sweep` SHALL no longer sweep it, and the 3 mails SHALL still be listed with the connection's name marked `removed`

### Requirement: CON-009 The server certificate is trusted explicitly
A mail connection SHALL log in only over TLS. A certificate that does not validate against the public CAs for the host SHALL be used only after a user trusts its SHA-256 fingerprint, shown with its subject and validity; the fingerprint SHALL then be matched exactly, whatever names the certificate holds. Any other certificate SHALL be refused before the login, as `certificate changed`, until trusted. Trusting SHALL be audited.

#### Scenario: CON-009.a Trusting a self-signed certificate
- **GIVEN** a test IMAP server with a self-signed certificate issued for `127.0.0.1` only
- **WHEN** a user tests the new connection, sees the fingerprint, and trusts it
- **THEN** the next test SHALL log in and show `reachable`, and the audit log SHALL record who trusted which fingerprint

#### Scenario: CON-009.b A changed certificate is refused
- **GIVEN** a connection that trusts one certificate, whose server now presents another
- **WHEN** a sweep or a test runs
- **THEN** no `LOGIN` SHALL reach the server, the connection SHALL show `certificate changed` with the new fingerprint, and it SHALL work again only after a user trusts the new one

#### Scenario: CON-009.c No plain-text login
- **GIVEN** a server that does not offer `STARTTLS`
- **WHEN** a connection with security `starttls` is tested
- **THEN** the test SHALL fail with `server does not offer STARTTLS`, and no `LOGIN` SHALL reach the server

#### Scenario: CON-009.d A certificate that validates needs no trust step
- **GIVEN** a test IMAP server on `imap.example.com` whose certificate is issued for that name by a CA the instance trusts
- **WHEN** a user tests a new connection to it
- **THEN** the test SHALL log in without asking to trust a fingerprint

### Requirement: CON-010 Testing a mail connection
The `Test` action of a mail connection SHALL connect, check the certificate (CON-009), log in, list the mailboxes and report: `reachable` with the time taken, the number of messages in `INBOX`, the sent mailbox it found and whether the server offers `MOVE`; or `not reachable`, `login failed` or `certificate changed` with the reason. The last result SHALL be shown on the connections page. A test SHALL change nothing on the server (MIN-001).

#### Scenario: CON-010.a A working connection
- **GIVEN** a test IMAP server with 4 messages in `INBOX`, a mailbox `Sent` with the attribute `\Sent`, and `MOVE` among its capabilities
- **WHEN** a user tests the connection
- **THEN** the page SHALL show `reachable` with the time taken, `4 messages in INBOX`, the sent mailbox `Sent` and `moves supported`

#### Scenario: CON-010.b Nothing listening
- **WHEN** a user tests a connection whose port refuses connections
- **THEN** the page SHALL show `not reachable` and say, in plain words, that the server isn't running or that a mail bridge on this computer isn't running or isn't logged in, and SHALL not link to a runbook

#### Scenario: CON-010.c A wrong password
- **WHEN** a user tests a connection whose server refuses the login
- **THEN** the page SHALL show `login failed` and suggest checking the user name and password

### Requirement: CON-011 Mail connection presets
The form SHALL offer the presets `Proton Bridge`, `Gmail` and `Other IMAP server`. A preset SHALL only fill in fields of the general form, including the mailbox action settings (CON-012), and show help. The `Proton Bridge` preset SHALL find its host as described in CON-013. Every field SHALL stay editable, and a connection SHALL behave the same with or without a preset.

#### Scenario: CON-011.a The Proton Bridge preset
- **GIVEN** a bridge-like test IMAP server answering on `127.0.0.1:1143`, and no other candidate answering
- **WHEN** a user chooses `Proton Bridge`
- **THEN** the form SHALL hold host `127.0.0.1`, port `1143` and `starttls`, its help SHALL say that the password is the one Bridge shows, not the Proton password, and that the certificate is confirmed in one step when the connection is tested, and it SHALL not link to a runbook

#### Scenario: CON-011.b The Gmail preset
- **WHEN** a user chooses `Gmail`
- **THEN** the form SHALL hold host `imap.gmail.com`, port `993` and `tls`, and its help SHALL say to use an app password, which needs 2-Step Verification on the Google account

#### Scenario: CON-011.c A preset only fills in the form
- **GIVEN** a connection added with the `Gmail` preset, whose host a user then changes to `imap.example.com`
- **WHEN** it is tested and swept
- **THEN** it SHALL connect only to `imap.example.com`, and its stored settings SHALL be the same as those of a connection typed in by hand with the same values

#### Scenario: CON-011.d Presets fill in the mailbox action settings
- **WHEN** a user chooses `Proton Bridge`, then `Gmail`, then `Other IMAP server`
- **THEN** the form SHALL hold label mode `label mailboxes`, label prefix `Labels/`, completed folder `\Archive` and folder prefix `Folders/`; then `label mailboxes`, no prefix and `\All`; then port `993`, `tls`, `keywords` and `\Archive`; and `Tidy this mailbox` SHALL stay off each time

#### Scenario: CON-011.e Bridge not answering
- **GIVEN** no candidate answers on port `1143`
- **WHEN** a user chooses `Proton Bridge`
- **THEN** the host field SHALL be empty, and the help SHALL say that Bridge isn't running or isn't logged in on this computer, and to start it and choose the preset again

### Requirement: CON-012 Mailbox action settings
A mail connection SHALL hold: `Tidy this mailbox` (off by default), the label mode (`keywords`, `label mailboxes` or `off`), the label prefix, the completed folder (by the attribute `\Archive` or `\All`, or by name), the folder prefix and the noise folder name (`Noise` by default). Turning tidying on SHALL be refused unless the completed folder is found on the server, and SHALL be audited. The connection test SHALL report label support, the completed folder and `MOVE`.

#### Scenario: CON-012.a Tidying is off until turned on
- **GIVEN** a new mail connection
- **WHEN** a mail is triaged
- **THEN** no mailbox action SHALL be proposed or applied, and the Mailboxes page SHALL show `Tidy this mailbox` as off

#### Scenario: CON-012.b Turning it on checks the server
- **GIVEN** a server with no mailbox that has the attribute `\Archive`
- **WHEN** a user turns on `Tidy this mailbox` with the completed folder `\Archive`
- **THEN** it SHALL be refused with a message naming the missing folder, and once the folder exists, turning it on SHALL succeed and be in the audit log

#### Scenario: CON-012.c The test reports what the server can do
- **GIVEN** a server with `MOVE` and `UIDPLUS`, a mailbox `Archive` with the attribute `\Archive`, and `PERMANENTFLAGS` without `\*`
- **WHEN** a user tests a connection with label mode `keywords`
- **THEN** the result SHALL say `moves supported`, `completed folder: Archive`, and that this server can't keep labels as keywords

### Requirement: CON-013 Finding this computer from the container
For a service on the computer that runs the container (a local mail bridge, Ollama, LM Studio), a preset SHALL fill in the first of these candidate hosts that answers on the service's port within three seconds overall: `host.docker.internal`, `host.containers.internal`, the address requests to the web UI arrive from (when it is not the container's own), and `127.0.0.1`. A mail bridge answers with an IMAP greeting, a model runtime with any HTTP response.

#### Scenario: CON-013.a The address the UI is reached from
- **GIVEN** UI requests that arrive from `169.254.73.254`, and a bridge-like test IMAP server that answers only at that address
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
A user SHALL be able to mark an `openai_compatible` model connection as an embedding model, used for searching by meaning. An embedding connection SHALL be a candidate only for embedding workloads (LLM-018), SHALL NOT be offered in a conversation (CHT-012), and SHALL be listed as such. Its test (CON-005) SHALL embed one short text and show the vector length. An `anthropic` connection SHALL NOT be marked as an embedding model.

#### Scenario: CON-015.a Adding a local embedding model
- **WHEN** a user adds `laptop-embed` of kind `openai_compatible` with base URL `http://host.containers.internal:11434/v1`, model `embed-local`, class `local`, marked as an embedding model, and tests it against a server that answers vectors of length 768
- **THEN** the connections page SHALL list it as an embedding model tied to this instance, with `reachable` and the vector length `768`

#### Scenario: CON-015.b Anthropic cannot embed
- **WHEN** a user submits an `anthropic` connection marked as an embedding model
- **THEN** the page SHALL say that this kind of connection cannot be used for searching by meaning, and nothing SHALL be stored

#### Scenario: CON-015.c Not offered in chat
- **GIVEN** `local-chat` and the embedding model `laptop-embed`
- **WHEN** a user opens the model choice of a conversation
- **THEN** it SHALL offer Auto and `local-chat`, and SHALL NOT offer `laptop-embed`
