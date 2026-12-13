# Architecture overview

Status: v1.0 (2026-12-02, change `constitution-assistant-platform`). This page gives the big picture. The
normative details live in the capability specs under `openspec/specs/`, the decisions live in the ADRs. See also
[constitution.md](constitution.md).

> **Where the code is.** Roadmap step 1 (`platform-reset`) is in: the container, the app vault, users and the
> audit log, the `local_dir` storage backend with the permanent lease, and the dev loop. Step 7c
> (`storage-drivers-sync`) replaces the restic backups with a cloud storage mirror ([ADR 0017](adr/0017-cloud-storage-drivers.md)). The LLM gateway sends every AI task to the one model the user
> chose, after the name finder and the pattern rules hid what must not leave, and keeps the egress log
> ([runbooks/models.md](runbooks/models.md), ADR 0020). Scopes, the
> assistant and the modules follow in the next steps ([roadmap.md](roadmap.md)).

## Runtime and deployment

```
 laptop (Linux, Windows or macOS; docker, podman, wslc, …)
 ┌─────────────────────── autodo container (one image, non-root, tini) ───────────────────────┐
 │ FastAPI app + API :8443 (own CA) · in-process scheduler · vault (keys in memory after login) │
 │ core: scopes, memory, tools/autonomy, action log, links · modules · adapters · LLM gateway   │
 └──────┬───────────────────┬─────────────────────────────┬────────────────────────┬────────────┘
        │ /state (volume)   │ storage backend (encrypted) │ host gateway           │ outbound HTTPS
        ▼                   ▼                             ▼                        ▼
   working DB (SQLCipher), local_dir | sync_folder |    Proton Bridge (IMAP),    hosts declared by
   instance settings, TLS, Google Drive | S3 | WebDAV   Ollama / LM Studio       connections: LLM
   tied-connection secrets | Proton Drive (spike)       (tied to this machine)   providers, APIs
```

- **Model B** (owner decision): each person runs one container on their own laptop.
  - The UI listens on `127.0.0.1:8443`, with LAN as an opt-in per instance.
  - It is never exposed to the internet (P1).
- **Setup:** `docker run …` plus the one-time setup token from the log. The setup wizard does the rest: first
  user, recovery sheet, cloud storage (P14, [ADR 0005](adr/0005-container-runtime.md)).
- **Shared data:** instances share data through the storage backend. One holds the write lease, and the others
  are read-only (P15, [ADR 0007](adr/0007-shared-data-lease.md)).
- **Jobs** (sweeps, scoring, cloud sync) run only on the lease holder while the vault is unlocked. On start and on
  taking the lease, the scheduler catches up, and the briefing says how far behind each source was.
- **Dev loop:** `compose.dev.yaml` runs the same runtime image with the source mounted and hot reload, plus a
  test IMAP server and a scripted fake LLM (ADR 0005 amendment).

## Connections

A connection is a configured instance of an adapter: a mailbox, an LLM endpoint, a storage backend, an inbox
folder, a bank API.
- **Portable** connections work on every instance. Their credentials are in the vault. Examples: a cloud LLM key,
  Google Drive.
- **Tied** connections (`instance:<id>`) work only on the instance that created it. Examples: Proton Bridge, a
  local folder, a local LLM. Their machine-specific details live in that instance's `/state`, encrypted.
- **On other instances,** a tied connection shows its history and is marked "not reachable here". Jobs that need
  it wait until its instance holds the lease.

## Components and data flow

```
 SOURCES (adapters)            CORE                                        TARGETS (modules)
 ─────────────────             ────                                        ─────────────────
 Proton Bridge (IMAP) ─┐       ingest: raw object (encrypted, dedup) ──┐   todos, deadlines (+ .ics feed)
 file inbox / upload ──┼──►    scope.assign ─► item (one scope) ───────┼─► document archive
 bank files / APIs ────┘       extraction workloads ─► links ──────────┤   ledger, BTW preparation
                               memory (facts, rules, episodes) ◄───────┤   mailbox actions (labels, moves)
                               tools + autonomy ─► action log (why, undo)
                                        │
                                        ▼
                               LLM gateway (ADR 0020): hide (patterns, name finder) ─► the chosen model
                                                       ─► check the answer ─► put the names back
```

- **Ingest (P4):**
  - Raw input is stored once as an encrypted, content-addressed object.
  - Each item records its source, adapter version and batch.
  - Re-import never duplicates.
- **File inbox (planned, [#97](https://github.com/hongaar/autodo/issues/97)):** one place where users drop
  miscellaneous files (bank statements, contracts, invoices, letters, photos). Each file goes to the tool of
  the module that handles it, the same tools that mail attachments go to: a file the CAMT.053 source reads goes
  to `ledger.import_statement` (LED-014), and anything else goes to `archive.file` (ARC-002). Until the inbox
  exists, statements come in through the ledger's upload form and as mail attachments (MTR-014).
- **Items and links:**
  - Mail, documents, todos, deadlines, contracts, transactions and memory facts are items.
  - Each item belongs to exactly one scope (P11).
  - Typed links connect them (mail → document → contract → deadline → todo).
- **Subjects ([ADR 0011](adr/0011-subjects.md)):** people, houses, cars and other things are items too, each in
  one scope. Items link to the subjects they are about, and facts on a subject (with optional well-known keys)
  give workloads targeted context, drive deadlines and feed redaction.
- **Scopes ([ADR 0009](adr/0009-scopes-as-data.md)):** areas, a user-defined flat list with one default area.
  Each area has its own charter, memory and settings; nothing is inherited, and no code branches on a scope's
  name.
- **Assistant core ([ADR 0010](adr/0010-autonomy-and-action-log.md)):**
  - Modules and adapters register tools with effect classes.
  - Autonomy is set per scope and tool.
  - Every action is in the action log with its reason and an undo.
  - Approvals, edits and undos feed memory and model scores.
  - One executor (`AssistantService.request`, `src/autodo/assistant.py`) runs every acting tool. It reads the
    effective level, records the action, and either stops (`off`), records a proposal (`suggest`) or runs the
    tool inside a savepoint of the same transaction (`act_with_undo`, `act`). A failing tool rolls back to the
    savepoint and leaves a `failed` action. State changes are compare-and-set, so a proposal is decided once.
  - Actions a user starts are applied directly with the user as actor. Irreversible tools stay at `suggest`
    or `off`.
  - Kept actions lead to an `autonomy.raise` proposal; repeated undos lower the level, audited as the
    assistant. Local answers the user keeps agreeing with pause the cloud escalation of a workload (LLM-012).
  - Chat (`chat.respond`) sends the offered tools as data in its request; the model answers with a reply and
    tool calls, and the app runs them through the executor (at most 4 requests per message).
- **UI** ([ADR 0018](adr/0018-dedicated-frontend.md), [ui.md](ui.md)): a React app in `frontend/`, built to
  static files that the instance serves at its root, on the JSON API under `/api` (platform/web-api).
  - the daily screens: Today (the report and its cards), Mail, Papers, Money, and Find or ask on every screen
  - the Back office: what I did, what I may do, what I know, connections, privacy and this computer;
    Settings in three views
  - setting up, logging in and First run

## Ports and adapters (P6)

Ports live in `src/autodo/ports/` and adapters in `src/autodo/adapters/`. Each port has a shared contract
suite in `tests/contract/`, and an import-linter rule forbids `core` and `ports` from importing `adapters`.

| Port | Adapters (planned) |
|---|---|
| `StorageBackend` | `local_dir` (the store in the volume), `google_drive` and `proton_drive` (the cloud mirror, step 7c, ADR 0017) |
| `CloudDriver` (sign-in) | `google_drive` (OAuth device flow, `drive.file`), `proton_drive` (the official CLI's sign-in link) |
| `LlmProvider` | `openai_compatible` (OpenAI, Ollama, LM Studio), `openrouter` (sign-in with PKCE), `anthropic`, `fake`, `record_replay`; each lists its models and sits behind a host-guarded HTTP client |
| `NameFinder` | `spacy` (`nl_core_news_md`, `en_core_web_md`, in the image; ADR 0020), `fake` |
| `MailSource` / mailbox actions | `imap` (Proton Bridge first), later `gmail_api`, `msgraph` |
| `StatementSource` (bank statement files) | `camt053` (step 7); bank APIs later |
| `CalendarSink` | `ics_feed`: a personal feed URL per user on the app's own HTTPS server (localhost, LAN when enabled), and a download (step 6) |
| `OcrEngine` | `ocrmypdf` (the Debian package, run as a command; ADR 0015) |
| `SecretStore` | `vault` (ADR 0006) |
| `Scheduler` | `in_process` |
| `PlatformProbe` | `container` |
| `ScopeSession` (scopes, items, memory) | `sqlite` (step 3, inside the working database's session) |
| `AssistantSession` (actions, autonomy, links, subjects, chat, feedback, personal eval cases) | `sqlite` (step 4, inside the working database's session) |

## Trust boundaries

| Zone | Contents | Network | LLM |
|---|---|---|---|
| **Z0 Instance** | Container: DB, vault (keys in memory), core, UI, scheduler, local OCR | LAN for the UI only, opt-in | — |
| **Z1 Host services** | Proton Bridge, Ollama / LM Studio, reached through the host gateway | local only | local models (tied connections) |
| **Z2 Cloud storage** | The user's Proton Drive or Google Drive folder for this vault. It only ever holds vault-encrypted data and the vault header's wrapped keys (P1) | outbound to the driver's declared hosts; the Proton CLI through an allowlisting proxy | — |
| **Z3 LLM providers** | Hosted models as configured | outbound HTTPS to the provider host the connection declares | after redaction (P5): hard identifiers always removed; names, addresses, email addresses and amounts by the name finder unless the user turned it off |
| **Z4 Mail and API sources** | Mail through Bridge; later Gmail/Graph, bank APIs (read-only, P3); ECB exchange rates and the release check against autodo.now, both switchable | outbound to declared hosts, with method and path guards for financial APIs | — |
| **Dev** | Claude Code and the dev container: code and synthetic fixtures only (P2, P5) | — | — |

### Egress
- No fixed allowlist any more. Each connection declares the hosts it talks to, and its HTTP client refuses every
  other host.
- The connections page lists every declared host.
- The egress log records every LLM call that leaves the machine: provider, model, workload, field names, payload
  hash, tokens, cost and time.

## Storage

- **`/state`** (local volume, one instance):
  - the SQLCipher working database (`db/autodo.db`)
  - `instance.json` (instance id, LAN access, certificate host names, storage backend, the cloud driver and
    account), written by the UI
  - `cloud/credentials.enc` (the cloud driver's sign-in, sealed with the vault's `cloud` key)
  - `tls/`
  - `lockout.json` (setup, login and recovery counters) and `setup.json` (the setup token's HMAC)
  - tied-connection details, encrypted with the vault key (from step 2)
  - `locks/` and `staging/`
- **Local store** (`local_dir` at `/state/storage`, always in the volume):
  - `vault/header.json` (key slots)
  - `objects/<hh>/<hmac>` (encrypted raw input, documents, mail)
- **Cloud storage** (optional, strongly recommended; [ADR 0017](adr/0017-cloud-storage-drivers.md)): one folder
  per vault with `vault.json`, `objects/…` and `instances/<id>/…` (encrypted `instance.json`, the newest
  database generation and its manifest). The `sync` job keeps it up to date. Each file
  has one writer ([ADR 0007](adr/0007-shared-data-lease.md)).
- **Neither `/state` nor a `local_dir` backend may resolve inside a git worktree** (P2).

## LAN access
The instance serves `127.0.0.1:8443`. LAN access is turned on in the UI, which then shows the `run` flag that
publishes the port on the LAN interface, and offers the instance CA certificate for download (see
[runbooks/container.md](runbooks/container.md)). Each user logs in with their own password, which also unlocks the
vault (ADR 0006).
