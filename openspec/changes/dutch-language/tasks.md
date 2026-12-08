# Tasks: dutch-language

## 1. Language setting
- [ ] 1.1 Tests for LNG-001.a, LNG-001.c, CFG-001.d, CFG-003.d (tagged `@pytest.mark.spec`)
- [ ] 1.2 `language` in `InstanceSettings` (default `en`), wizard first step with the choice preselected from `Accept-Language`, `Name and home network` page with the choice, audit entry

## 2. Translation infrastructure
- [ ] 2.1 Tests for LNG-002.a (template AST check and key table completeness) and LNG-002.c (formats)
- [ ] 2.2 Key table `texts.py`, `t()` for templates and Python with the request's language, `formats.py` and Jinja filters
- [ ] 2.3 Dutch glossary in `docs/ui.md`

## 3. Translate the UI
- [ ] 3.1 Move every template text and every label, help text and message in `ui.py` and the page modules into the table; map core validation messages to keys
- [ ] 3.2 Dutch texts complete; recovery sheet and briefing in Dutch
- [ ] 3.3 Tests for LNG-001.b, LNG-002.b, LNG-002.d, LNG-005.a (quick jump keywords in both languages)

## 4. Assistant
- [ ] 4.1 Tests for LNG-003.a and LNG-003.b with the fake provider
- [ ] 4.2 `writes_for_people` on workloads, language sentence in the router
- [ ] 4.3 Dutch synthetic eval cases and per-language accuracy; tests for LNG-004.a, LNG-004.b, LNG-004.c

## 5. Checks in Dutch
- [ ] 5.1 Tests for LNG-006.a and LNG-006.b (axe and design rules on the Dutch inventory)

## 6. Finish
- [ ] 6.1 Add `platform/language` (`LNG`) to `docs/capabilities.md` as living; changelog fragment
- [ ] 6.2 Run `uv run python -m tools.gate`; every gate must pass
