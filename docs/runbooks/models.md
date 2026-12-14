# Runbook: AI models

autodo reaches language models only through the LLM gateway (spec `llm/gateway`, ADR 0020). One model of your
choice does every AI task. Nothing is set up by default: until you choose a model, AI work waits with the reason
`no model chosen`, and Today says so.

Everything below is in the Back office, under **Connections**. Each form opens in a side sheet.

## 1. Add an AI service

Press **Add an AI service** and pick one:

| Service | How it connects | Where the text goes |
|---|---|---|
| **LM Studio or Ollama**, on this computer | **Look for it**: autodo finds the runtime through the host gateway (`host.containers.internal`, `host.docker.internal`) or on the LAN. Start the runtime and its server first. | Nowhere. The service is tied to this instance; other instances show it as not usable here. |
| **OpenRouter** | **Sign in with OpenRouter**: its page opens in a new tab (PKCE, a callback to autodo's own address). Allow autodo there; the tab comes back to Connections. If the browser cannot come back, paste the code OpenRouter shows. | `openrouter.ai`, after names are hidden |
| **Anthropic** | A key: **Open Anthropic's key page** (`platform.claude.com/settings/keys`), make a key, set a monthly spend limit there, and paste it. Anthropic does not allow other apps to sign in with a Claude account. | `api.anthropic.com`, after names are hidden |
| **OpenAI** | A key from `platform.openai.com/api-keys`, the same way | `api.openai.com`, after names are hidden |

A key is checked straight away by asking the service for its model list. It is stored in the encrypted database
and never shown again. **Change the key** keeps the old key until the new one checks out.

Each service talks only to the host of its base address. Its client refuses any other host, redirects included.

## 2. Choose the model

**Choose another model** on the model row lists the models of every service, grouped by service, with each one's
price. **Use this** makes it the model for all AI work (setting `ai.model`, stored as `<service>/<model>`).
**Its models** on a service's row shows that service's own models, for the work and for searching by meaning.

Model lists come from the services: Anthropic's and OpenAI's model endpoints, OpenRouter's catalogue (with prices)
and LM Studio's own list (which says which models embed). A list older than a day is fetched again when you open
a sheet. When the chosen model leaves its service's list, the service row says **Needs you** with
**Choose a model**.

## 3. Searching by meaning

**Searching by meaning** is off until you pick an embedding model (setting `ai.embedding_model`). LM Studio and
Ollama have them; a model on this computer costs nothing. On a service on this computer, **This one is for
searching** marks a model that the list does not mark as an embedding model.

## 4. Prices

Each model has a price per million input and output tokens, from the first of:
1. a price you typed (**Set its price** in the service's sheet),
2. the service's own list (OpenRouter),
3. the price list shipped with the release, `backend/autodo/core/llm/model_prices.toml`, with the date it was checked,
4. free, for a model on this computer,
5. unknown: the model can still be used, and its calls are recorded without a cost.

Costs count against **Most I may spend on AI in a month** (setting `ai.monthly_limit`). Once it is reached, AI
work waits until the next month.

## 5. What leaves the machine

Before any request to a model that is not on this computer:
- IBANs, BSNs, card numbers, Dutch passport and ID-card numbers and phone numbers are replaced by placeholders such
  as `[IBAN_1]`, always.
- With **Hiding names and numbers** on (setting `ai.hide_names`, the default), the name finder in the container
  (spaCy, `nl_core_news_md` and `en_core_web_md`) replaces names, addresses, email addresses and amounts. If it
  cannot run, the call waits with the reason `names could not be hidden`. Turning it off asks first.
- Values autodo already knows, such as the names and licence plates of subjects, are replaced as well.

The placeholders are put back in the answer. **Privacy** lists every request that left: the task, the fields and
how many values were hidden. The egress log keeps the service and host, the model, a SHA-256 of the exact body,
tokens, cost and duration, never the text.

## 6. Measuring models (developers)

The synthetic eval sets ship with the repository, not with the app. Run them against any endpoint, outside the app
and CI:

```bash
uv run python -m tools.llm_eval --workload mail.triage \
  --base-url http://127.0.0.1:1234/v1 --model qwen2.5-7b-instruct
```

It prints the accuracy per language. Never point it at real data.
