# ADR 0002: Local-first hybrid LLM policy

- Status: **superseded** by [ADR 0008](0008-hybrid-llm-routing.md) (2026-12-02, change `constitution-assistant-platform`). Accepted
  earlier by owner decision, 2026-11-29.
- Date: 2026-11-30

## Context
Mail, transactions and bank-page screenshots are sensitive. Sending them to the Claude API means the data leaves
the machine, which conflicts with "local only" unless it is scoped carefully.

## Options
1. Claude for everything: best quality, but all runtime data goes to Anthropic.
2. Claude only on redacted, minimal data.
3. **Local model (Ollama) for runtime personal data, Claude for building the system, and opt-in redacted
   escalation per capability.**
4. Local only, no exceptions.

## Decision
Option 3, codified as constitution P5 and P7:
- The `llm-gateway` port has adapters for `ollama` (default), `anthropic_redacted` (opt-in per capability) and
  `null` (for tests).
- Every external call is recorded in `egress_log`: capability, field names sent, payload hash, timestamp.
- Redaction rules come from each capability's spec. By default no IBAN, BSN, full name, address or amount is
  sent.
- Claude Code works on code and synthetic fixtures only. `.claude/settings.json` denies access to the data dir
  and the `pass` store.
- The browser-fetch harness (which sends screenshots) is opt-in per source, and the UI labels those sources.
- The local model is chosen through an eval harness, with JSON-schema output, and pinned by digest.
  - **Hardware baseline (2026-11-30):** a laptop with an Intel Core Ultra and no discrete GPU. The integrated
    Arc GPU shares system RAM.
  - Run Ollama on the Windows host (Vulkan, or CPU), reachable from WSL over mirrored localhost.
  - Candidates are small models, 3–8B at Q4. gpt-oss-20b or 14B models only if RAM allows (32 GB) and the evals
    show a real gain.
  - All LLM work is batch: hourly triage, and categorisation at import time.
  - The eval harness must reject models or backends that produce garbage output on this iGPU. That is a known
    llama.cpp risk on Intel iGPUs (see docs/integrations.md).

## Consequences
- Triage and categorisation quality depends on the local model, so we need eval sets and a review queue.
- The LLM can be swapped without touching core (P6).

## Amendment (2026-12-02, change `constitution-assistant-platform`)
Superseded by [ADR 0008](0008-hybrid-llm-routing.md):
- Local models remain supported, as connections tied to their machine.
- They are no longer the mandatory default.
- Hosted providers are configurable rather than fixed to Claude.
- The split is decided per workload by policy and measured performance.

The hardware notes above still inform the local-model spike (issue #26).
