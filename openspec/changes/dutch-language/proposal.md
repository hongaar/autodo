# Proposal: dutch-language

## Why
autodo serves Dutch households and small Dutch companies, but every page and every assistant answer is in
English. The owner wants a Dutch version as soon as possible (#32), with English still available, and decided
on 2026-12-07 that the language is one setting per instance for now.

## What changes
- A new capability `platform/language` (prefix `LNG`): one instance language, `Nederlands` or `English`.
  - The web UI follows it: every page, message, help text, glossary label, the recovery sheet and the briefing.
    Dates, numbers and amounts use the `nl-NL` format in Dutch.
  - The assistant follows it: every workload that writes text for people (chat replies, reasons, todo titles,
    proposed facts and rules, area descriptions) gets one plain sentence naming the language, and writes in it.
  - Texts already stored (old chat messages, todo titles, facts) are not rewritten when the language changes.
  - Eval sets get Dutch synthetic cases for `mail.triage`, `mail.extract_actions`, `chat.respond` and
    `redact.entities`, so models are also scored on Dutch input.
  - A gate check fails on visible English in a Dutch page: every template text and every label in `ui.py` must be
    marked for translation and have a Dutch translation. The design rules (UIX-013) and the accessibility check
    (UIX-010) also run in Dutch.
  - Quick jump (UIX-011) finds pages by their Dutch names as well as the English ones.
- `platform/settings-ui`:
  - CFG-001: the wizard's first step (the machine name) also asks for the language, preselected from the
    browser. Pages before the choice follow the browser.
  - CFG-003: the `Name and home network` page can change the language. The change is audited and takes effect
    on the next page.
- Per-user languages stay out of scope (a later backlog item if needed).

## Constitution check
- **P1** (outbound hosts): no new host. **P5** (LLM egress): no new egress. The only new text sent to a model is
  one fixed sentence in the instructions (for example `Write every text meant for the user in Dutch.`). It
  passes through the same redaction and egress log as the rest of the instructions. Dutch eval cases are
  synthetic and follow MSC-002's mode rules (the `redact.entities` set stays `local_only`).
- **P2**: Dutch fixtures are synthetic only (fake names, `FAKE` IBANs, example.com).
- **P6**: core gets the language as a plain value (`en` or `nl`). Catalogues and formatting live in the web
  adapter. **P11**: nothing branches on a scope's name. **P12**: no new dependency (Jinja2's own i18n extension
  and the standard library's `gettext`), so no stack ADR. **P14**: the setting lives in the UI.
- **P16**: changing the language is audited. No other principle is touched, and none is violated.

## Scenario IDs
| ID | Status |
|---|---|
| LNG-001.a, LNG-001.b, LNG-001.c | added |
| LNG-002.a, LNG-002.b, LNG-002.c, LNG-002.d | added |
| LNG-003.a, LNG-003.b | added |
| LNG-004.a, LNG-004.b, LNG-004.c | added |
| LNG-005.a | added |
| LNG-006.a, LNG-006.b | added |
| CFG-001.d | added (CFG-001 modified) |
| CFG-003.d | added (CFG-003 modified) |

No scenario is removed or renumbered. CFG-001.a to .c and CFG-003.a to .c keep their text.

## New outbound host or LLM egress
None.
