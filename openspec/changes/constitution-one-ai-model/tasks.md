## 1. Check the name finder on the NAS's kind of CPU

- [x] 1.1 Benchmark spaCy's Dutch and English pipelines (`_sm`, `_md`, `_lg`; `_md` chosen) on an x86_64 machine without AVX (or QEMU with a non-AVX CPU model): load time, memory with both loaded, and texts per second on 200 synthetic mails. Record the numbers in ADR 0020.
- [x] 1.2 Build the synthetic redaction set (at least 50 Dutch and 50 English texts with expected names, addresses, email addresses and amounts) under `tests/fixtures/synthetic/`, and measure recall per kind. If names or addresses fall below 90 percent, stop and bring the numbers to the owner before going on (GLiNER is the fallback, ADR 0020).

## 2. Constitution, ADRs and docs

- [x] 2.1 Rewrite P5 and extend P14 in `docs/constitution.md` as in the proposal; bump it to version 1.11 with this change id.
- [x] 2.2 Update the P5 summary in `openspec/config.yaml`.
- [x] 2.3 Mark ADR 0020 accepted, set ADR 0008 to superseded by ADR 0020, and add spaCy to the stack in ADR 0004 through ADR 0020.
- [x] 2.4 Update `docs/architecture.md`, `docs/integrations.md` and the glossary in `docs/ui.md` (AI service, the model I use, searching by meaning) to the current state, without notes on what was removed.
- [x] 2.5 Edit the Purpose sections of `llm/gateway` and `llm/scoring`, which archiving does not touch.

## 3. The name finder

- [x] 3.1 Tests for RED-009.a to .d, RED-010.a and .b, LNG-011.a (tagged).
- [x] 3.2 A names port in core and a spaCy adapter, with the pipelines pinned in `pyproject.toml` and baked into the image; a fake adapter for tests.
- [x] 3.3 Redaction runs pattern rules, then the name finder, then known values, for every request to a model not on this computer; the name finder's failure or a 30 s timeout makes the call wait.
- [x] 3.4 Remove `redact.entities`, the redaction profiles and the area profile settings.

## 4. One model

- [x] 4.1 Tests for LLM-001.a, LLM-006.a/.b, LLM-008.a/.b, LLM-009.a to .d, LLM-014.a/.b, LLM-015.a to .c, LLM-017.e, LLM-018.a to .c, LLM-019.a/.b, LLM-020.a to .d, LLM-021.a/.b, MSC-010.a, RED-001.a to .d (tagged); keep the tests of LLM-001.b/.c, LLM-017.a to .d passing.
- [x] 4.2 Replace the router with one call path: check input, redact when the model is not on this computer, call, validate, restore, measure, log.
- [x] 4.3 Settings: add `ai.model` and `ai.embedding_model`; keep `ai.hide_names` (RED-011); drop `ai.mode`, `ai.judge_rate`, `ai.without_local_masking` and the policy rows; `ai.threshold` now marks `low confidence`. Edit the schema in place (no migration before v1.0.0).
- [x] 4.4 Remove in-app eval runs, the judge, personal eval sets, escalation pauses and named-model calls; keep the developer harness (tests for MSC-005.a, MSC-008.a, LNG-011.b).
- [x] 4.5 Update the callers and their tests: MTR-003.a/.b, MTR-008.a, CHT-002.a/.b, SCP-007.a to .c, ARC-003.a to .e, ARC-005.a/.b, MEM-004.a/.b, MEM-005.a/.b, ACT-001.a/.b, SRH-009.a to .c, TUN-013.a, TDO-005.a/.b, LNG-003.a/.b, SET-011.a.

## 5. AI services, model lists, sign-in and prices

- [x] 5.1 Tests for CON-001.a to .c, CON-004.a/.b, CON-005.a to .d, CON-015.a to .c, CON-016.a to .d, CON-017.a to .d, CON-018.a to .c, CON-019.a to .d, CON-020.a/.b (tagged), with fake Anthropic, OpenRouter and LM Studio servers.
- [x] 5.2 Store services with their model lists instead of model connections with a class; drop the `enabled` column.
- [x] 5.3 Model lists for `anthropic`, `openai_compatible` (with LM Studio's native list) and `openrouter`.
- [x] 5.4 OpenRouter sign-in: PKCE, state, callback route, pasted code, key exchange; declare `openrouter.ai` as the service's host.
- [x] 5.5 The guided key for Anthropic and OpenAI, checked by listing models.
- [x] 5.6 The shipped price list `src/autodo/data/model_prices.toml`, and a release-checklist step that refreshes it.

## 6. Screens

- [x] 6.1 Tests for CFG-011.a to .k, CFG-012.a to .c, CFG-025.a to .c, CON-018.a/.c, RED-011.c (tagged; Vitest and pytest-playwright).
- [x] 6.2 Connections: the model row, searching by meaning and hiding names (On/Off), AI services with their models, and the side sheets for choosing, adding (sign-in, guided key, found on this computer) and changing a key.
- [x] 6.3 Privacy without the switch; Settings without the removed AI settings; first run's AI question.
- [x] 6.4 Keep the four copies in sync: code, `/gallery`, `docs/redesign/` and `docs/ui.md`, and the prototype canvas (after the owner approved the prototype fork).

## 7. Finish

- [x] 7.1 Changelog fragment `changelog.d/constitution-one-ai-model.md`.
- [x] 7.2 Run `uv run python -m tools.gate`; every gate passes.
