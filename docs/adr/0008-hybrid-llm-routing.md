# ADR 0008: Hybrid LLM routing and scoring

- Status: superseded by [ADR 0020](0020-one-ai-model-and-a-name-finder.md) (2026-12-13). Was accepted 2026-12-02, change `constitution-assistant-platform`; supersedes ADR 0002.
- Date: 2026-12-02

## Context
autodo is becoming an assistant that triages mail, extracts actions and document fields, assigns items to
scopes and maintains its own memory.
ADR 0002 made a local model the default and allowed Claude only as a redacted, opt-in escalation. That has three
problems:
- quality depends entirely on a small model on a laptop without a discrete GPU
- the provider was fixed
- there was no way to measure which model is good enough for which job

The owner first wanted to drop local models entirely. They then chose a hybrid:
- local models where available, for confident triage and for redaction
- hosted models for redacted workloads
- the app deciding the split from user preferences and measured performance

## Options
1. Cloud only, with configurable providers. Simplest, but every payload leaves the machine, and nothing redacts
   names or addresses.
2. Local first with opt-in redacted escalation (ADR 0002). Private, but slow and weak on this hardware, and fixed
   to one provider.
3. **Hybrid routing per workload.** Adapters declare workloads, the user sets a policy for each, and a router
   picks a model per call using measured scores.
4. A third-party router framework (LiteLLM, LangChain). Many providers out of the box, but it hides exactly the
   parts that are specific to autodo (redaction, policy, scoring) and adds a large dependency.

## Decision
Option 3, on a thin port of our own.
- **Models are connections** (`platform/connections`):
  - Local runtimes (Ollama, LM Studio, any OpenAI-compatible host service) are tied to their instance.
  - Hosted models are portable, with their key in the vault.
  - Each model has a class: `local`, `cloud_small` or `cloud_large`.
- **Adapters:** one over the official `openai` SDK, which covers OpenAI and every OpenAI-compatible endpoint
  (Ollama, LM Studio, OpenRouter, Mistral, vLLM), and one over the official `anthropic` SDK. A fake adapter and a
  record/replay adapter serve dev and tests.
- **Workloads** are declared by adapters and modules. Each declares:
  - its input and output JSON schema, with a confidence field in the output
  - sensitivity (its redaction profile)
  - whether it needs tool calls
  - typical context size
  - a minimum quality
  - a default policy
- **Policy per workload** (the user edits it, and the defaults come from the adapter):
  - `local_only`, `split` or `cloud_only`
  - a preferred class
  - an escalation threshold
  - `without_local_redaction: send | wait`
  - an optional monthly budget
- **Router, per call:**
  1. **Redaction.** It runs whenever any part of the call will leave the machine.
     - Pattern rules always run: IBAN, BSN with the eleven-test, card, passport and ID numbers, phone numbers.
     - A local `redact.entities` workload adds names and addresses when a local model is reachable.
     - Placeholders are stable within a call and are restored in the output.
  2. **Candidates:** the models the policy allows and this instance can reach, ordered by preferred class and
     then by score.
  3. **Cascade under `split`:** local first. It escalates to `cloud_small`, then to `cloud_large`, when
     confidence is below the threshold or the output fails schema validation.
  4. **No allowed model reachable:** the work waits.
  5. **No local model reachable:** `without_local_redaction` decides whether the call goes out with only the
     pattern rules applied, or waits.
- **Scoring per workload and model:**
  - **Measured:**
    - accuracy on synthetic eval sets in the repo, and on a personal eval set built from user corrections, which
      is stored only in the encrypted data
    - schema-valid rate, latency, cost and escalation rate
  - **Quality reviews:**
    - a sampled `cloud_large` judge on redacted input, never for `local_only` workloads
    - thumbs up or down and undos in the UI, recorded against the model that produced the result
  - **Use:** the router adjusts within the user's policy, and never overrides `local_only`.
- **Egress log:** provider, model, workload, field names, payload hash, tokens, cost and time for every call
  that leaves the machine. Payloads are not logged in plain text.
- **Embeddings** are a workload (`index.embed`) like any other.

## Consequences
- Personal data other than hard identifiers can reach a hosted provider when the user's policy allows it. P5
  makes that visible per workload, and the egress log records it.
- Local quality and speed on a laptop without a discrete GPU set the default thresholds. The spike in issue #8 measures
  them.
- New providers are new adapters, or simply a new base URL for an OpenAI-compatible one. Core doesn't change.
- Evals against real models are opt-in and stay out of CI, so CI never needs keys or network access.

## Amendment (2026-12-02, change `constitution-local-first`)
- **`split` is renamed `local_first`** (constitution v1.1, P5). The meaning is unchanged: start on a local model
  and move to a cloud model only when the local answer is unsure or invalid. Wherever this ADR or the 2026-12-02
  design doc says `split`, read `local_first`.
- **Where the cascade starts.** Under `local_only` and `local_first` it always starts at `local`. The preferred
  class becomes a *cloud start class* (`cloud_small` or `cloud_large`), set only under `cloud_only`. Before
  this, `split` with a cloud preferred class behaved almost like `cloud_only`.
- **Three model classes, one of them local.** No `local_small` or `local_large` for now:
  - the target laptop has no discrete GPU and runs 3–8B models
  - several local models are already ranked by score within the `local` class
  - a second local tier adds latency before the cloud

  The spike in issue #8 revisits this. Adding a class later is additive.

## Spike notes (issue #8)
To be filled in by the local-model spike. Record per candidate model and runtime: hardware, runtime and version,
model and quantisation, accuracy and schema-valid rate on the synthetic eval sets (`uv run python -m tools.llm_eval`),
median latency per item, and whether the output was garbage on the iGPU.
Then record the chosen defaults:
- escalation threshold per workload (step 2 ships `0.80` for test workloads and `0` for `redact.entities`)
- judge sample rate (step 2 ships `0.05`)
- request timeouts (step 2 ships 120 s for local models, 60 s for cloud models)
- whether a second local class (`local_large`) is worth its latency (constitution-local-first amendment)
