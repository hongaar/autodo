# Tasks

## 1. Store and core

- [ ] 1.1 Migration: nullable `workload` on rules; tables `tuning_examples` and `tuning_settings`
- [ ] 1.2 Tuning declaration on `Workload`; test workload `example.sort` in the test fixtures (test TUN-001.a)
- [ ] 1.3 Settings resolved per area like autonomy, audited (test TUN-002.a)
- [ ] 1.4 Stops, bars, fallback and the stop sentences in EN and NL (tests TUN-003.a, TUN-003.b, TUN-012.a)
- [ ] 1.5 Examples from corrections, one per item and workload (tests TUN-004.a, TUN-004.b)
- [ ] 1.6 Example selection and trimming; examples in the request input under redaction (tests TUN-005.a, TUN-005.b)
- [ ] 1.7 Forgetting examples (test TUN-006.a)
- [ ] 1.8 Rules for one workload in the effective context (tests MEM-002.a, MEM-002.b, TUN-010.a)

## 2. Mail

- [ ] 2.1 `mail.triage` declares tuning and applies the bars in the sweep (tests MTR-015.a, MTR-015.b)
- [ ] 2.2 A corrected category stores an example (test MTR-008.a)

## 3. Labelling, preview and saving

- [ ] 3.1 Labelling list with `Right` and other values (test TUN-007.a)
- [ ] 3.2 Preview as a background run with the `preview` call mark, counts and changed rows (tests TUN-008.a, TUN-013.a)
- [ ] 3.3 The confirmation with call count and cloud permission (test TUN-008.b)
- [ ] 3.4 Saving applies to new items, audited (test TUN-009.a)

## 4. Web

- [ ] 4.1 `How it sorts` page with sections, defaults sentence, sliders, guidance lines, examples, labelling and preview; examples also on the memory page (test TUN-011.a, pytest-playwright)
- [ ] 4.2 Links from the area page, the Mail page and a mail's page (tests TUN-011.a, MTR-015.a)
- [ ] 4.3 Texts in English and Dutch; `scripts/ui shots` for the page, light, dark and phone

## 5. Eval

- [ ] 5.1 Synthetic tuning eval set `mail.triage.tuning.json`, with the guardrail lint passing
- [ ] 5.2 `tools.llm_eval --tuning` with and without examples (test MSC-009.a, against the local test server)

## 6. Finish

- [ ] 6.1 Changelog fragment `changelog.d/tuning.md`; mark `assistant/tuning` living in `docs/capabilities.md`
- [ ] 6.2 Run `uv run python -m tools.gate`; every gate passes
