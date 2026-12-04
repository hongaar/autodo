# Runbook: models

autodo reaches language models only through the LLM gateway (spec `llm/gateway`, ADR 0008). Nothing is set up
by default: until you add a model, every model call waits with the reason `no model reachable`.

## 1. Add a local model (Ollama, LM Studio)

Run the runtime on the host, then on **Connections** add:
- **Provider kind:** `openai_compatible`
- **Base URL:** the host as the container sees it, for example `http://host.containers.internal:11434/v1` for
  Ollama or `http://host.containers.internal:1234/v1` for LM Studio. A LAN machine is entered by its IP address
  (`http://192.168.1.30:11434/v1`). Host names other than `localhost` and the host-gateway names are refused for a
  local model, so "local" is something the app can check.
- **Model id:** as the runtime names it, for example `qwen2.5:7b-instruct`
- **Class:** `local`. A local model is tied to this instance; other instances show it as `not reachable here`.

Press **Test**. `reachable` with a time means the model answered.

## 2. Add a cloud model

- **Provider kind:** `anthropic` for the Anthropic API, `openai_compatible` for OpenAI, OpenRouter, Mistral or any
  other provider with the chat completions API
- **Base URL:** the provider's `https` endpoint, for example `https://api.openai.com/v1`
- **Class:** `cloud_small` for a fast, cheap model, `cloud_large` for the strongest one. The large class also acts
  as the judge.
- **API key:** stored in the encrypted database and never shown again. Leave the field empty when editing to keep
  it.
- **Prices:** per million input and output tokens, in the currency set on **Workloads** (default `USD`). Costs and
  budgets use them; without prices, calls cost 0.

Each connection talks only to the host of its base URL. Its client refuses any other host, redirects included,
and **Connections** lists every declared host.

## 3. Set the policy per workload

On **Workloads**, each workload shows its redaction profile and its policy:

| Setting | Meaning |
|---|---|
| `local_only` | never leaves this machine; waits while no local model is reachable |
| `local_first` | starts on a local model; moves to `cloud_small`, then `cloud_large`, when the answer's confidence is below the threshold or it does not match the schema |
| `cloud_only` | starts at the cloud start class (`cloud_small` or `cloud_large`) |
| Escalation threshold | the confidence (0 to 1) an answer needs to be accepted |
| Without local redaction | for workloads with the entities profile: `send` goes out with only identifiers redacted when no local model can redact names and addresses; `wait` holds the work |
| Monthly budget | once reached, cloud models are skipped for the workload until the next month |
| Judge sample rate | the share of accepted answers a `cloud_large` model rates (never for `local_only`) |

`redact.entities` is always `local_only`; it is the local pass that finds names, addresses, email addresses and
amounts before anything goes to a cloud model.

## 4. What leaves the machine

Before any request to a cloud model, IBANs, BSNs, card numbers, Dutch passport and ID-card numbers and phone
numbers are replaced by placeholders such as `[IBAN_1]`, and put back in the answer. Values autodo already
knows, such as the names and licence plates of subjects (ADR 0011, from step 4), are replaced first, as
`[PERSON_1]` or `[CAR_1]`, ignoring case and matching whole words only. This happens even when no local model is
reachable. **Egress log** lists every
request that left: who, which connection and host, the model, the workload, the field names, a SHA-256 of the
exact body, tokens, cost and duration. It never stores the text.

## 5. Scores and evals

**Scores** shows, per workload and model over 30 days: eval accuracy, schema-valid rate, median latency,
escalation rate, judge score and cost this month. **Run evals** sends the synthetic eval sets shipped with the app
(never your data) to one model and records its accuracy. Within a class, the router tries the most accurate model
first.

Developers can run the same sets from the repository against any endpoint, outside the app and CI:

```bash
uv run python -m tools.llm_eval --workload redact.entities \
  --base-url http://127.0.0.1:11434/v1 --model qwen2.5:7b-instruct
```
