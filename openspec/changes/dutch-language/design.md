# Design: dutch-language

## Decision 1: a plain key table (owner's choice, 2026-12-08)
The owner chose option B over Jinja2's i18n extension (A) and Babel (C).
- One table in the web adapter maps a stable key to its English and Dutch text, for example
  `"login.submit": ("Log in", "Inloggen")`. It sits in `texts.py` beside `ui.py`, because `ui.py` is already about
  1200 lines; `ui.py` imports it and its glossaries (`WORKLOAD_GLOSSARY`, `TOOL_GLOSSARY`, `HELP`, labels) become
  keys in it.
- Templates call `{{ t("login.submit") }}`; texts with values use named fields, `t("todos.count", n=3)`, filled in
  after the lookup and escaped as usual. Python code calls the same `t(key, lang, **fields)`.
- Keys are grouped by page or area (`login.*`, `todos.*`, `glossary.workload.*`) so a template's texts read
  together.
- No new dependency, so no stack ADR (P12).
- The gate check of LNG-002.a walks each template's Jinja AST and fails on any `TemplateData` with letters
  (markup and whitespace are allowed). It collects every `t("…")` key from the templates and from the adapter's
  Python source, and fails on a key the table lacks, a key missing a text in either language, and a key nothing
  uses. Keys must be literal strings so the check can read them statically.

## Decision 2: where the language lives
In `InstanceSettings` in `/state` next to `lan` (`"language": "nl"`), because the owner chose one language per
instance and LAN access already lives there. A missing key reads as `en` (LNG-001.a). It is not synced to cloud
storage (other instances on the same storage keep their own language). Changing it goes through the existing
instance settings route and audit entry (CFG-003).

## Decision 3: how the assistant learns the language
- `Workload` gets a flag `writes_for_people: bool` (default `False`). The workloads in LNG-003 set it.
- The router (core) gets the language as a plain value from a callable injected at start, the same way it gets
  other settings. For a flagged workload it appends one fixed sentence to the instructions:
  `Write every text meant for the user in Dutch (nl-NL).` or `… in English.` The sentence is a constant in core;
  no adapter code enters core (P6). It passes through `redactor.redact` like the rest of the instructions.
- Eval cases gain an optional `"language"` field (default `en`). `run_evals` uses the case's language sentence, and
  the scoreboard groups accuracy per language when a set has both (LNG-004).
- The fake provider's scripts can match on the language sentence, so tests cover both languages.

## Formatting
A small `formats.py` in the web adapter: `date`, `datetime`, `number` and `money` per language. Dutch month names
are a fixed tuple; amounts are integer minor units in, string out (P10, no floats). Jinja filters call it with
the request's language.

## What leaves the machine
Only the one fixed language sentence, inside the instructions of flagged workloads, through the existing
provider adapters, redaction and egress log. No new host.

## Risks
- Volume: 76 templates and about 1200 lines of `ui.py`. The work is mechanical; the AST check keeps it complete.
- Core error messages (validation in `core/`) are English strings shown in the UI. The web adapter maps each one
  to a table key; core keeps returning them unchanged, and a test fails on a core message without a key.
- Longer Dutch labels can break the control-height and overflow rules; LNG-006 runs those rules in Dutch.
