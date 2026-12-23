# Runbook: AI models, for maintainers

How the LLM gateway picks prices, what it logs, and how to measure models (spec `llm/gateway`, ADR 0020). Adding
a service, choosing the model and what leaves the computer are in the docs for users:
<https://autodo.now/docs/ai-models>.

Each service talks only to the host of its base address; its client refuses any other host, redirects included.
Model lists come from the services (Anthropic's and OpenAI's model endpoints, OpenRouter's catalogue with prices,
LM Studio's own list) and are fetched again when older than a day. The name finder is spaCy with
`nl_core_news_md` and `en_core_web_md`, in the container.

## Where a price comes from

Each model has a price per million input and output tokens, from the first of:
1. a price you typed (**Set its price** in the service's sheet),
2. the service's own list (OpenRouter),
3. the price list shipped with the release, `backend/autodo/core/llm/model_prices.toml`, with the date it was checked,
4. free, for a model on this computer,
5. unknown: the model can still be used, and its calls are recorded without a cost.

Costs count against **Most I may spend on AI in a month** (setting `ai.monthly_limit`). Once it is reached, AI
work waits until the next month.

## The egress log

**Privacy** lists every request that left: the task, the fields and
how many values were hidden. The egress log keeps the service and host, the model, a SHA-256 of the exact body,
tokens, cost and duration, never the text.

## The recorder

To read what a model got and answered, turn on **Look inside AI calls** in **Privacy**. It keeps the text of the last
50 calls (at most 10 MB) for 24 hours, in the memory of the process only: not in the database, a log, a file, the
backup or cloud storage (spec LLM-023 to LLM-025). Stopping it or restarting autodo deletes everything, so with the
dev stack a change to the backend empties it. A chat call shows only to the user who asked. Checks of a connection and
embeddings are not recorded. To compare a prompt before and after a change, use the eval sets below.

**How the model does** in Privacy comes from the measurements every call leaves, with or without the recorder.

## Measuring models

The synthetic eval sets ship with the repository, not with the app. Run them against any endpoint, outside the app
and CI:

```bash
uv run python -m tools.llm_eval --workload mail.triage \
  --base-url http://127.0.0.1:1234/v1 --model qwen2.5-7b-instruct
```

It prints the accuracy per language. Never point it at real data.
