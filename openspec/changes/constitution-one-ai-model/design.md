# Design: one AI model of your choice, names hidden by a name finder

## Context

Today a call goes through a router (ADR 0008): the workload's policy picks classes of models, a cascade escalates
from local to online on low confidence, a local language model hides names first (`redact.entities`), and scores
from eval runs and a sampled judge reorder the candidates. The owner chose to replace all of it with one model
the user picks, and a name finder in the container. This design also covers how a user connects AI services.

## Goals and non-goals

Goals:
- one sentence decides which model does the work, readable by someone who is not technical (docs/ui.md)
- names can be hidden on any hardware autodo supports, including a NAS without AVX or a GPU, and that is the default
- connecting a service takes as little copying as each provider allows, and the model list and prices come from
  the provider where it publishes them

Non-goals:
- per-task model choice, fallbacks between models, automatic model ranking
- signing in with a Claude subscription (not allowed for third-party apps) or Anthropic Linked billing (needs a
  hosted back end, against P1)
- signing in with ChatGPT: a spike first (see Open questions)

## Decisions

### 1. One model, chosen in Connections
- The setting `ai.model` names one model connection (a service plus a model id). Every workload except embedding
  workloads calls it. Embedding workloads call `ai.embedding_model`, which may be empty: then searching by
  meaning is off and search finds by words only.
- The call path: check the input, redact when the model is not on this computer, call, check the answer, restore
  placeholders, log. No candidates, no escalation. Confidence stays in every workload's answer: below
  `ai.threshold` an answer is kept but marked `low confidence`, and the callers that act on it (scope.assign,
  document.extract_fields) leave the item for the user, as they do now.
- When the chosen model cannot be reached, the call waits with the reason, as today (LLM-006). There is no
  fallback model.
- In chat, the reply is made by the chosen model. Picking a model per question goes.
- A model is "on this computer" when its host is loopback, the host gateway or a private LAN address, the rule
  CON-001 already uses for `local`. The class field goes; "on this computer" is derived from the host.

### 2. The name finder
- A port in core (`ports/names`) with one operation: find spans of kind `NAME`, `ADDRESS`, `EMAIL`, `AMOUNT` in a
  text, with a language hint. Core redaction uses it after the pattern rules and before the known values, then
  numbers placeholders as RED-002 does.
- The adapter uses spaCy's medium Dutch and English pipelines (`nl_core_news_md`, `en_core_web_md`, about 55 MB
  each; the small ones found too few names, ADR 0020), CPU only, no torch:
  - `PERSON` (English) and `PER` / `PERSON` (Dutch) become `NAME`
  - `MONEY` and a currency pattern become `AMOUNT`
  - email addresses come from a pattern, not the model
  - addresses come from patterns (Dutch postcode with house number and street, house number lines) plus `FAC` and
    `LOC` spans that sit next to a postcode
- The language is the item's detected language, else the instance language; both pipelines run when unsure.
- The models are pinned by version in the image and loaded once per process. Expected memory is about 200 MB with
  both loaded, which fits the NAS budget (6 GB, 1 to 2 GB spare after DSM and Proton Bridge).
- Its contract tests run synthetic texts in both languages. A recall floor on the synthetic set is part of the
  gate, so a model update that misses names fails CI.
- If spaCy's recall is too low on real mail, GLiNER is the next option, at the cost of torch (about 0.7 GB). That
  is a later decision, not part of this change.

### 3. AI services and their models
- A connection becomes an AI service: kind (`anthropic`, `openai_compatible`, `openrouter`), base URL, credential
  (key or token, write-only, CON-003), and the list of models it last reported. Choosing a model stores the
  service and the model id. Several services may be connected; only the chosen model is called.
- Model lists:
  - `anthropic`: `GET /v1/models` (id, display name, max input tokens)
  - `openai_compatible`: `GET /v1/models`; for LM Studio also `GET /api/v1/models`, which says `llm` or
    `embedding` and whether a model is loaded
  - `openrouter`: `GET /api/v1/models`, with prices per token
- The list is fetched when a service is added, when it is checked, and when the model picker opens if the list is
  older than a day. A chosen model that disappears from the list makes the service say "Needs you".

### 4. Connecting
- **OpenRouter:** "Sign in with OpenRouter" opens `https://openrouter.ai/auth` in a new tab with a PKCE challenge
  and a callback to autodo's own address (`/connections/openrouter/callback`). autodo exchanges the code at
  `https://openrouter.ai/api/v1/auth/keys` for a key, which is stored like any key. The user may set a credit
  limit on OpenRouter's page. When the browser cannot come back to autodo (a phone on the LAN with a strict
  certificate setup), OpenRouter's page shows a code that the user pastes; the same exchange follows.
- **Anthropic and OpenAI:** a guided key. The sheet says in three steps what to do, with a button that opens the
  provider's key page (`https://platform.claude.com/settings/keys`, `https://platform.openai.com/api-keys`), and a
  hint to set a monthly spend limit there. Pasting the key checks it at once by listing models; a refused key
  says so next to the field.
- **LM Studio and Ollama:** found on this computer (CON-013). When LM Studio answers 401, the sheet asks for its
  API token, with where to find it in LM Studio.

### 5. Prices
- A price list, `src/autodo/data/model_prices.toml`, ships with each release: per provider kind and model id, input
  and output price per million tokens, its currency and the date it was checked. A release task refreshes it.
- The price of a model is, in order: a price the user typed, the provider's list (OpenRouter), the shipped price
  list, free for a model on this computer, else unknown. Connections says where the price came from.
- Cost arithmetic stays integer micro-units (LLM-008).

### 6. Screens
- **Connections, AI:** three rows. The chosen model, by name, saying where it runs, with "Choose another model".
  "Searching by meaning", On or Off. "Hiding names and numbers", On or Off; turning it off asks first. Under them,
  one row per AI service with "Its models", "Change the key" for a key service, and "Remove", then "Add an AI
  service". Choosing a model, a service's models, adding and changing a key all open in the side sheet of
  CFG-011, so the rows never shift.
- **Privacy:** the chosen model and where it runs, and *Hide names first* with its state; identifiers are always
  hidden. Then cost, the limit and what was sent, as now.
- **Settings:** the AI group keeps the monthly limit, the currency, "How sure an answer must be" and thinking.
- **First run:** "Which AI shall I use" offers the services, finishes with a model picked, and "Not now".

## Data that leaves the machine

Only through the chosen model's adapter, to the host of its service, after the pattern rules, the name finder
and the known values have run, unless the model is on this computer. The egress log stays as it is. OpenRouter's
key exchange sends the code and verifier to `openrouter.ai`, nothing about the user's data.

## Ports and adapters

- `ports/llm`: one `complete` and one `embed` call on a model connection; adapters `anthropic`,
  `openai_compatible` (also used for OpenRouter's calls), fake and replay.
- `ports/names`: new, adapters `spacy` and a fake for tests.
- Core imports neither spaCy nor any provider SDK (P6).

## Risks

- spaCy models can miss names in short, informal mail. Mitigation: the recall floor in the gate, known values
  (RED-005) for names autodo already knows, and GLiNER as the next step.
- thinc and blis run slower without AVX on the J4125. A benchmark on a non-AVX machine is the first task.
- One model means no automatic fallback; a provider outage pauses AI work until it is back or the user picks
  another model. Today shows this as Foggy with one fix.
- The price list goes stale between releases; prices a user types win, and the date checked is shown.

## Open questions

1. **Sign in with ChatGPT.** It lists models and bills the user's Plus or Pro plan, and it is open to
   open-source apps that run locally. Its callback is a `127.0.0.1` listener, which autodo in a container or on a
   NAS cannot be, and the terms for background use (mail sorting at night) are unclear. Proposed: a spike issue.
2. **Embedding model.** Decided by the owner (2026-12-13): searching by meaning stays, as a second, optional model
   choice. With nothing picked, Find matches words only.
