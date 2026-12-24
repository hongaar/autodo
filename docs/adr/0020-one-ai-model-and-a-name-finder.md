# ADR 0020: One AI model of your choice, and a name finder

- Status: accepted (owner approval 2026-12-13, change `constitution-one-ai-model`)
- Date: 2026-12-13
- Supersedes: [ADR 0008](0008-hybrid-llm-routing.md). Amends: [ADR 0004](0004-stack.md) (spaCy joins the stack)

## Context
ADR 0008 routes every call: a policy per workload picks model classes, a cascade escalates from a local model to
online ones, a local language model hides names first, and eval runs and a sampled judge rank the candidates.
On screen this became three places (Connections, Privacy, Settings) that together decide where a task runs, and
the owner found it hard to follow. The household server (docs/server/plan.md) has a Celeron J4125 without AVX or
a GPU: a local language model would take 0.5 to 2 minutes per mail just to hide names.

## Options
1. **Keep the router, simplify the screens.** Same machinery behind one page. The NAS still cannot hide names.
2. **Assign jobs to models.** The user maps groups of tasks to models ("hiding names → local model, the rest →
   online"). Clearer than modes, but still several models to keep reachable, and still a language model for
   hiding names.
3. **One model for every task, and a name finder (NER) in the container for hiding names.** Simplest to explain;
   hiding names works on any CPU autodo supports.

## Decision
Option 3, owner's decision of 2026-12-13.
- `ai.model` names one model of a connected AI service; every workload uses it. `ai.embedding_model` names an
  optional embedding model for searching by meaning. No classes, modes, cascade, judge or in-app eval runs.
- A model is on this computer when its service's host is loopback, the host gateway or the LAN. It gets the text as
  it is. Every other request gets the pattern rules (hard identifiers), then the name finder (names, addresses,
  email addresses, amounts), then the known values. The name finder is one switch, *Hide names first*, on by
  default; turning it off asks first, and identifiers are replaced whatever it says. While it is on and the name
  finder cannot run, nothing goes online.
- **Name finder:** spaCy with `nl_core_news_md` and `en_core_web_md`, CPU only, no torch, pinned and baked into the
  image, behind a port of its own. Emails and Dutch addresses come from patterns next to the model's spans.
  A find needs a word with a capital, a common word on its own is not a name, and in a text that is clearly Dutch or
  English the other language's pipeline counts only for full names. The finder reads the input, not autodo's own
  instructions, and what it finds is replaced as whole words. Dropping the other pipeline altogether lost foreign
  names in Dutch mail (recall 97 to 88 percent on made-up mail).
  A recall floor on a synthetic Dutch and English set, and a limit on ordinary words hidden, are part of the gate. GLiNER is the fallback if real recall is
  too low, at about 0.7 GB more for torch.
- **AI services:** a service holds the provider kind, base URL, key and its model list. Ways to connect, as each
  provider allows (checked 2026-12-13):
  - OpenRouter: sign-in with OAuth PKCE, which returns a key the user controls; prices come with its model list
  - Anthropic and OpenAI: a guided key. Claude subscriptions may not be used by third-party apps, and Anthropic's
    Linked billing needs the app maker's own back end, which P1 rules out
  - LM Studio and Ollama: found on this computer; LM Studio's own model list says which models embed
  - OpenAI's Sign in with ChatGPT is not offered, owner's decision of 2026-12-14 (spike #279): the guided key keeps
    OpenAI on a par with Anthropic. See "Sign in with ChatGPT" below for what it would take
- **Prices:** a price list ships with each release for providers whose API has none; a price the user types wins.

## Consequences
- One row in Connections says which model does the work, and Privacy can say plainly whether names are hidden.
- No automatic fallback: when the chosen model is down, AI work waits and Today shows it.
- Quality now depends on the chosen model alone; the developer harness still measures models on the synthetic
  eval sets.
- The image grows by spaCy and two medium pipelines (about 130 MB together).

## Measurements
Measured on the synthetic redaction set (120 Dutch and English texts, `tests/fixtures/synthetic/redaction_set.py`):

| Pipelines | Load (both) | Memory (both) | Speed | Name recall |
|---|---|---|---|---|
| `_sm` | about 1 s | about 300 MB | faster | 66 to 75 percent: too low |
| `_md` (chosen) | 3.2 s | 590 MB | about 116 texts a second | Dutch 100 percent, English 97 percent |
| `_lg` | slower | 1.5 GB | slower | no better than `_md` |

- On an x86_64 cloud host. Under QEMU with a Nehalem CPU (no AVX, as on the J4125) the `_md` pipelines run:
  load 21 s and 0.46 s a text, emulated, so slower than real hardware would be.
- Email addresses and amounts come from patterns and are found every time. The gate keeps a floor: 90 percent for
  names and addresses, 95 percent for email addresses and amounts (`tests/contract/test_name_finder.py`).

## Sign in with ChatGPT
Checked 2026-12-14 against OpenAI's developer docs (`developers.openai.com/siwc`) and the Sign in with ChatGPT
Terms. It is a preview, open without asking to open-source apps that run on the user's own machine.
- **Sign-in:** OAuth with PKCE at `auth.openai.com`. The first sign-in registers a client per user and host
  (`client_id=dynamic_agent_client`, a stable `ext_agent_host_id` per host), with no client secret. Refresh
  tokens rotate.
- **Callback:** only `http://127.0.0.1:<port>/auth/callback`, on the computer that runs the browser; `localhost`
  is refused and there is no device code. A desktop install could publish a loopback port. On a server reached
  over the LAN the user would copy the address of the empty `127.0.0.1` page back into autodo.
- **Calls:** only the Responses API, with `store: false` and `stream: true`. No `max_output_tokens`,
  `temperature` or system messages, and no embeddings. That makes it a provider kind of its own next to the chat
  completions adapter.
- **Terms:** requests come from a runtime only that user controls. One user's plan never serves another user's
  requests. Tokens are stored locally. Background use, such as sorting mail at night, needs the user's express
  consent first. Training and retention for this route are not documented.
- **Limits:** usage counts against the user's ChatGPT plan. On Plus, the five-hour limit is shared with the
  user's own chats. At the limit the API answers `429 subscription_sharing_usage_limit_exceeded` with no reset time.
