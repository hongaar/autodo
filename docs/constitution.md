# autodo constitution

**Version 1.18 (2026-12-26, change `update-button`).** These principles override any spec, design, task
list or instruction. To change them, open an OpenSpec change titled `constitution: …`. It needs explicit
approval from the owner.

## P1 Local runtime, never exposed
autodo runs only on the users' own machines, as a single container image on a local container runtime
(ADR 0005). Each user may run their own instance. The UI listens on localhost by default. LAN access, and access
from the household's own tailnet (a private network the household controls), are opt-in settings per instance,
over HTTPS with a per-user login. The UI is never exposed to the internet. The one
exception is a user's own calendar feed: a user may turn on a separate listener that answers nothing but a
read-only `GET` of that user's feed at an unguessable URL, so that a calendar service can fetch it. It is off by
default, serves no page, API or file of the app, and the user is told before turning it on which data the
calendar service will hold. To publish it, and to serve the UI to the household's tailnet only, autodo may run
Tailscale's own program while a public feed or tailnet access is on. That program reaches Tailscale's
coordination server and relays, and Let's Encrypt for its certificate,
through autodo's host-checking proxy, and may also send UDP to those relays, which that proxy can't check. There is no hosted autodo backend. Outbound traffic goes only to the hosts that the configured connections
declare: LLM providers, cloud storage, mail and API sources. Each adapter declares its hosts, and its HTTP
client refuses every other host, also for a helper program it runs. Anything autodo stores outside the
instance's own state (its cloud storage) is encrypted by the app vault first, except the vault header, which
holds only wrapped keys, and a readable copy of the papers that a user chose to keep in one place, after autodo
said that this copy is not encrypted.

The project website (autodo.now) and the image registry only distribute releases. They are not a hosted
backend: they hold no user data. The app makes no telemetry calls. Its one call to autodo.now is a release
check. It is on by default, but sends nothing until a user has accepted it on first run, and any user can
turn it off. It fetches only the public list of newest releases, sends nothing about the instance, its users
or its data, and downloads and installs nothing. Upgrading happens on the host (P14), by the launcher or by a
task the user set up there. A user may ask for it in the UI. The app only passes on that an update is wanted,
never which version or how.

The autodo app for phones is a client of the household's own instance, not a second place where autodo runs. It
shows that instance's own screens, talks only to the address the household gave it, keeps nothing but that
address, its certificate fingerprint, its own settings, and what its notifications need: a key from the instance that
can only ask whether autodo is locked and how many things need someone, and the opaque marks of the last answer. That
answer and the notifications never say what those things are. It makes no telemetry or analytics calls. Google Play
only distributes it, as the image registry distributes the image.

## P2 Code on GitHub, data never
The repository MUST NOT contain real financial data, mail, documents, credentials, tokens or personal
identifiers. These guardrails enforce that:
- the instance state (`/state`) and any local storage backend live outside any git worktree, and the app
  refuses to start if either resolves inside one
- the dev container mounts the repository only, never the data, the secrets or host keyrings
- `.gitignore`
- betterleaks in pre-commit and CI
- a fixture lint that rejects real-looking IBANs, BSNs and email addresses outside `tests/fixtures/synthetic/`
- Claude Code deny rules on data locations

## P3 No money movement, declared external effects
autodo MUST NEVER initiate payments, transfers, trades or any other movement of money, whatever the autonomy
setting or approval. Financial API credentials use read-only scopes (PSD2 AIS only, never PIS), and their
HTTP clients allow only declared methods and paths, enforced by contract tests. Every other effect outside
autodo (for example a mail flag, label, folder move or a calendar entry) MUST be declared by its adapter with
an effect class, `external_reversible` or `external_irreversible`. The adapter's contract tests prove it sends
nothing else. Irreversible effects (sending, deleting, signing, purchasing, submitting) need an explicit
approval from a user for each action.

## P4 Idempotent, auditable ingestion
Every imported record keeps its source, adapter version, import batch, and a pointer to the immutable raw
payload. Re-importing any input MUST NOT create duplicates: use source-native IDs where they exist, otherwise a
deterministic fingerprint. Every item and every number in the UI MUST be traceable back to its source record.
Corrections are new records or overrides. Raw data is never mutated.

## P5 AI on your terms
- AI models are configurable connections: hosted services and local runtimes are both first-class. Local
  runtimes are tied to the machine that serves them.
- Every AI task runs on one model that the user picks. A user can see and change it in the UI at any time.
  A model on this computer gets the text as it is; nothing is sent elsewhere.
- Before a payload goes to a model that is not on this computer, hard identifiers (IBAN, BSN, card numbers,
  passport and ID-card numbers) are ALWAYS replaced by pattern rules. Names, addresses, email addresses and
  amounts are replaced by a name finder that runs inside autodo's container. This is on by default; a user
  may switch it off after being told what that means. While it is on and the name finder cannot run, the
  payload is not sent.
- Every call that leaves the machine is logged: provider, model, task, field names, payload hash, tokens,
  cost and time. Payloads are not logged in plain text.
- Development agents (Claude Code) work on code and synthetic fixtures only, never on real data.

## P6 Adapters at the edges
Core domain logic MUST NOT import code that is specific to an institution, mail system, LLM provider, storage
backend or accounting package. Integrations implement ports, and each one passes the shared contract test suite
for its port. A new integration means a new adapter plus a new spec. Nothing in `core/` changes.

## P7 Browser automation is a last resort
Use it only when no API or export works. It is:
- opt-in per source
- never entering or storing credentials: the human logs in and performs SCA
- limited to allowlisted domains
- only downloading export files into the inbox
- required to abort on any payment, transfer, order or settings page

It never automates DigiD. The UI shows which sources send screenshots to an external LLM.

## P8 Recoverable by design
- Data lives in the instance's container volume. A cloud storage driver, chosen by the user, keeps an
  encrypted copy of it in the user's own cloud storage: the vault header, the objects and database
  generations. This copy is the only backup and restore path; there is no separate backup target and no
  export or import.
- Cloud storage is optional but strongly recommended. Without it, setup and the UI warn clearly that losing
  the computer or its volume loses the data.
- The instance holding the write lease (P15) syncs whenever it runs, at least daily. The UI warns prominently
  when the last successful sync is older than 48 hours.
- Recovery is "install the image → restore from cloud storage in the UI with the recovery key → run",
  following [the restore article](https://autodo.now/docs/restore/).
- The cloud copy holds the newest database generation and every object it refers to. Older points in time are
  left to the cloud provider's own version history.
- During the alpha, a release may sync to cloud storage before it can restore from it in the UI. The alpha
  ends when the owner declares the first stable release by publishing tag `v1.0.0` on the `stable` channel.
  Release candidates (`v1.0.0-rc.N` on `next`) are still alpha.
- From `v1.0.0`, an issue whose work changes stored data is done only when an automated test in the gate
  proves that a generation holding that data restores completely from a cloud storage copy.

## P9 Specs are the source of truth
Every behaviour change starts as an OpenSpec change. Every scenario has at least one automated test tagged with
its ID, and `spec_trace` must pass before a change is archived. Code that implements behaviour no spec
describes is a defect.

## P10 Money correctness
Amounts are integer minor units plus an ISO 4217 currency code. Each FX conversion stores its rate, source and
date. No floats anywhere in money paths. VAT and budgeting arithmetic has property-based tests.

## P11 Areas are data
Areas (scopes in the code) are a flat list that the users define, each with descriptive text that the assistant
uses as context. An instance always has at least one area, and one of them is the default. No code may branch on
an area's name or kind: areas differ only in their text, their enabled modules, their connections and their
autonomy settings. Every item (mail, document, todo, transaction, memory, and so on) belongs to exactly one area.
Aggregated views say which areas they include. Every action is attributed to the user who performed it, or to the assistant acting on a user's
instance, and to the instance it ran on. There is no authorization model yet: every user can see and do
everything.

## P12 Boring tech, tested
The stack is the one in [adr/0004-stack.md](adr/0004-stack.md), as amended by later ADRs, and changing it
takes an ADR. Testing:
- unit tests for core
- contract tests per port
- integration tests on synthetic fixtures
- Playwright for UI scenarios

Lint and type gates: ruff, plus pyright strict on `core/` and `ports/`. CI must be green before merge.

## P13 Retention
Business records (invoices, bank statements, ledgers) are kept for at least 7 years, the Dutch fiscal
*bewaarplicht*. They stay in the live data for that long, and the cloud copy (P8) holds them as long as the
live data does. There is no separate 7-year point-in-time history.

## P14 Self-contained, configured in the UI
- Everything autodo runs lives in its container image. The host provides only the container runtime, plus
  optional services the app reaches over declared local endpoints: a local LLM runtime
  (Ollama, LM Studio), mail bridges. Connections that depend on a host service are tied to that machine.
- The name finder and its language models are part of the image.
- The one host-side helper is the `autodo` launcher: a POSIX shell script and its PowerShell twin for Windows.
  It only drives the container runtime to install, start, stop, upgrade, roll back and remove the app. It keeps
  its own settings file on the host and one link, registered for the current user, that lets the UI start an
  upgrade the user then confirms. It keeps nothing else there, apart from mounting the one folder a user names
  for the readable copy of the papers, and never reads or changes the state of an instance it did not create.
- Every setting and administrative action is available in the web UI. Installing, upgrading and removing the
  app, starting the container, and reading the one-time setup token from its log are the only steps outside
  it. They need either the launcher or the runtime's own commands. An upgrade can be asked for in the UI, but
  the host carries it out. The CLI is a development and recovery tool.
- Data at rest is encrypted by the app vault (ADR 0006). Any user's login unlocks the vault. A recovery key,
  kept on the printed recovery sheet, can also unlock it.

## P15 One writer at a time
- When several instances share a storage backend (ADR 0007), at most one of them holds the write lease. The
  others are read-only and show who holds it.
- Each instance writes only its own files in the shared storage. Content-addressed objects are the exception,
  because the same name always means the same content.
- Diverging histories (forks) are detected and shown to the users, never merged automatically. No branch is
  deleted without a user's explicit choice.

## P16 Accountable autonomy
- Every action the assistant takes or proposes is logged with its reason, its inputs, the models used and its
  result. Every `internal` and `external_reversible` action can be undone from the log.
- Autonomy is set per scope and per tool (`off`, `suggest`, `act_with_undo`, `act`). The assistant may propose
  more autonomy, but a user confirms it. Nothing raises autonomy above what P3 allows.
- What the assistant has learned (facts, rules, preferences) is visible and editable per scope, with the source
  of each item.
