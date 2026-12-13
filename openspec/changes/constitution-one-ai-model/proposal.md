# constitution: one AI model of your choice, names hidden by a name finder

## Why

Choosing AI in autodo is hard to follow. A model is added in Connections with a class, names are masked by a
local model set up in Privacy, and "Where AI tasks run" with its thresholds sits in Settings. Behind them a
router moves each task between local and online models by policy, confidence and scores. The owner finds it
ambiguous, and the household server (a Synology DS224+ without AVX or a GPU) cannot run a local language model
fast enough to hide names: about 0.5 to 2 minutes per mail.

The owner decided (project thread, 2026-12-13):
- names are hidden by a name finder (NER) that runs inside autodo's container, never by a language model;
  hiding names is one switch, on by default, that a user may turn off (owner, later the same day)
- every AI task runs on one AI model that the user picks, which may be online or on their own computer
- the per-task policies, the router between models and "Where AI tasks run" go away

The owner also asked whether autodo can connect to an AI service by signing in instead of pasting a key, list the
models a service offers, and know their prices. What each service allows today (checked 2026-12-13):

| Service | Sign-in that autodo may use | Model list | Prices |
|---|---|---|---|
| Anthropic (Claude) | None. Claude.ai sign-in is not allowed in third-party apps, and Linked billing (beta) needs the app maker's own back end, which autodo must not have (P1). A key it is, with a guided path. | `GET /v1/models` | Not in the API: a price list ships with each release |
| OpenRouter | Yes: OAuth with PKCE, no app registration, returns a key the user controls, with an optional credit limit | `GET /api/v1/models` | In the model list |
| OpenAI (ChatGPT plan) | Possibly: "Sign in with ChatGPT" is open to open-source apps that run locally, but its callback and terms need a spike first | From the sign-in | Included in the plan |
| LM Studio, Ollama | Not needed: found on this computer (CON-013). LM Studio may ask for its own API token | LM Studio `GET /api/v1/models` (with type and loaded state), Ollama `GET /v1/models` | Free |

## What Changes

- **Constitution P5 is rewritten** (version 1.11): one model of the user's choice does every AI task; a name
  finder inside the container hides names, addresses, email addresses and amounts before anything goes online,
  unless the user switches that off; hard identifiers are always replaced by pattern rules. Per-workload policies and the `local_only`,
  `local_first` and `cloud_only` modes are gone. P14 names the name finder as part of the image.
- **One model.** Connections shows the chosen model in a row of its own, with "Choose another model", next to
  the AI services you connected; each service lists its own models. Choosing, adding and changing open in a side
  sheet. The model list comes from the service. Searching by meaning uses a separate embedding model when
  one is chosen. Model classes (`local`, `cloud_small`, `cloud_large`), switching a model off, escalation, the
  cascade, the judge and in-app eval runs are removed. A model counts as on this computer when its host is
  loopback, the host gateway or the LAN, as before.
- **Hiding names is one switch.** *Hide names first* stays, on by default, and is shown in Connections next to the
  model and in Privacy. Turning it off asks first. Hard identifiers are hidden whatever it says. "When I cannot
  hide names here", the area overrides of the redaction profile and the `redact.entities` workload are removed.
  While it is on and the name finder fails, nothing goes online and the call waits.
- **Connecting a service.** OpenRouter connects by signing in. Anthropic and OpenAI connect with a key, through a
  guided step that opens the provider's key page and checks the key by listing its models. LM Studio and Ollama
  are found on this computer, and the models they have are listed, with embedding models told apart.
- **Prices.** Each model shows its price per million tokens: from OpenRouter's list, from the price list shipped
  with the release for Anthropic and OpenAI, or free for a model on this computer. A user may still type a price.
- **Settings and Privacy.** "Where AI tasks run", "Share of answers I check" and "When I cannot hide names here"
  leave Settings. "How sure an answer must be" stays, and now means: below this I leave
  it for you to check. Privacy says what the name finder hides and whether it is on.

Not in this change: signing in with ChatGPT (a spike first), and the Connections screen fixes of #275.

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `llm/gateway`: one chosen model, no policy, candidates or cascade
- `llm/redaction`: the name finder replaces the local entity workload, behind one switch that is on by default
- `llm/scoring`: per-call measurement and the developer harness stay; in-app eval runs, the judge and personal eval
  sets go
- `platform/connections`: AI services, model lists, OpenRouter sign-in, guided keys, prices
- `platform/settings-ui`, `platform/settings-store`: Connections, Privacy and first run follow
- `platform/language`: Dutch eval cases without `redact.entities` or in-app eval runs
- `mail/triage`, `assistant/chat`, `assistant/scopes`, `assistant/memory`, `assistant/search`, `assistant/tuning`,
  `assistant/action-log`, `documents/archive`, `tasks/todos`: drop their policy, profile and eval-run wording

## Scenario IDs

| Requirement | Change | Scenarios |
|---|---|---|
| LLM-020 One model does every task | added | .a to .d |
| LLM-021 The model for searching by meaning | added | .a, .b |
| LLM-001, LLM-006 (renamed), LLM-008, LLM-009, LLM-014, LLM-015, LLM-017, LLM-018, LLM-019 | modified | LLM-001.a, LLM-006.a/.b, LLM-008.b, LLM-009.a/.c/.d, LLM-014.a/.b, LLM-015.a/.c, LLM-018.a to .c, LLM-019.a changed; the rest kept |
| LLM-002, LLM-003, LLM-004, LLM-005, LLM-007, LLM-012, LLM-013, LLM-016 | removed | all of theirs |
| RED-009 A name finder on this computer | added | .a to .d |
| RED-010 Nothing goes online without the name finder | added | .a, .b |
| RED-001 | modified | .a, .c wording |
| RED-003, RED-004, RED-008 | removed | all of theirs |
| MSC-010 Every call is measured | added | .a |
| MSC-005, MSC-008 | modified | .a of each |
| MSC-001, MSC-002, MSC-003, MSC-007 | removed | all of theirs |
| CON-016 AI services and their models | added | .a to .d |
| CON-017 Signing in with OpenRouter | added | .a to .d |
| CON-018 A guided key | added | .a to .c |
| CON-019 Prices | added | .a to .d |
| CON-020 Editing and removing a service | added | .a, .b |
| CON-001 (renamed), CON-004, CON-005, CON-015 | modified | CON-001.a to .c, CON-004.a/.b, CON-015.a to .c changed; CON-005 kept |
| CON-006, CON-007 | removed | all of theirs |
| CFG-011, CFG-012, CFG-025 | modified | CFG-011.b changed, .e added; CFG-012.b changed; CFG-025.a/.b changed, .c added |
| SET-011 | modified | .a kept |
| LNG-011 Eval sets and the name finder cover Dutch | added | .a, .b |
| LNG-003 | modified | .a changed |
| LNG-004 | removed | all of its |
| MTR-003, MTR-008, CHT-002, SCP-007, ARC-003, ARC-005, MEM-004, MEM-005, ACT-001, SRH-009, TUN-013, TDO-005 | modified | MTR-003.a/.b, MTR-008.a, CHT-002.a, SCP-007.a, ARC-003.c, ARC-005.b, MEM-004.a, SRH-009.b, TDO-005.b changed; the rest kept |

## Constitution check

This is a `constitution:` change and needs the owner's explicit approval.

- **P5 Hybrid LLM use** is rewritten. Proposed text:

  > ## P5 AI on your terms
  > - AI models are configurable connections: hosted services and local runtimes are both first-class. Local
  >   runtimes are tied to the machine that serves them.
  > - Every AI task runs on one model that the user picks. A user can see and change it in the UI at any time.
  >   A model on this computer gets the text as it is; nothing is sent elsewhere.
  > - Before a payload goes to a model that is not on this computer, hard identifiers (IBAN, BSN, card numbers,
  >   passport and ID-card numbers) are ALWAYS replaced by pattern rules. Names, addresses, email addresses and
  >   amounts are replaced by a name finder that runs inside autodo's container. This is on by default; a user
  >   may switch it off after being told what that means. While it is on and the name finder cannot run, the
  >   payload is not sent.
  > - Every call that leaves the machine is logged: provider, model, task, field names, payload hash, tokens,
  >   cost and time. Payloads are not logged in plain text.
  > - Development agents (Claude Code) work on code and synthetic fixtures only, never on real data.

- **P14 Self-contained** gains: "The name finder and its language models are part of the image."
- **P1** is unchanged: OpenRouter's sign-in page opens in the user's browser; autodo itself contacts only the
  hosts of the connections the user adds (`openrouter.ai` once connected). The price list ships in the image, so
  no host is contacted for prices.
- **P2, P3, P4, P6 to P13, P15, P16** are not touched. Providers stay behind the LLM port (P6); the name finder is
  behind a port of its own in core.
- `openspec/config.yaml`'s summary of P5 changes with it.

## Outbound hosts and LLM egress

- New host, only when a user connects OpenRouter: `openrouter.ai` (key exchange, model list and calls).
- LLM egress narrows by default: entity redaction no longer depends on a local model being reachable. While
  *Hide names first* is on and the name finder cannot run, nothing leaves. A user may turn it off after a
  warning; hard identifiers are still replaced, and the egress log says `names not hidden`.

## Impact

- ADR 0008 (hybrid routing) is superseded by [ADR 0020](../../../docs/adr/0020-one-ai-model-and-a-name-finder.md), proposed in this PR; ADR 0002 stays superseded.
- Code: the router, policy store, scoreboard and eval runner in `core/llm` shrink to one call path; a name-finder
  port and a spaCy adapter are added; Connections, Privacy, Settings and first run in `frontend/` change.
- Stack: spaCy with its medium Dutch and English pipelines joins the image (ADR 0020 amends ADR 0004). No torch.
- Data: no migration (rc data is wiped before install); the schema is edited in place.
- Issues: #257 ("AI task privacy per workload") and #63 ("hide the AI-task layer") are settled by this change.
