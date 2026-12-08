# Design: dutch-language

## Decision 1: how the web UI is translated (owner question, recommendation A)
| Option | What | For | Against |
|---|---|---|---|
| **A (recommended)** | Jinja2's built-in `jinja2.ext.i18n` extension. English text is the message id (`{% trans %}…{% endtrans %}`, `_("…")` in `ui.py`). The Dutch catalogue is one `nl.po` file in the web adapter, read at start by a small loader into a stdlib `gettext.GNUTranslations`-compatible object. | No new dependency, so no stack ADR (P12). Templates stay readable in English. `.po` is the format translators and tools know. | We write a small `.po` reader and our own `nl-NL` formatting (about 60 lines). |
| B | A plain key table in `ui.py` (`T["login.button"]`) with an English and a Dutch column. | Simplest code. | 76 templates turn into keys, so they become hard to read; no tooling. |
| C | A plus Babel for extraction, `.mo` compiling and CLDR formats. | Standard tooling and formats. | A new dependency (needs an ADR under P12) and a compile step in the build. |

The gate check of LNG-002.a works with A or C: it walks each template's Jinja AST and fails on any `TemplateData`
with letters outside a `trans` block (markup and whitespace allowed), and on any message id without a Dutch entry.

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
- Volume: 76 templates and about 1200 lines of `ui.py`. The work is mechanical; the AST lint keeps it complete.
- Core error messages (validation in `core/`) are English strings shown in the UI. They become message ids that
  the web adapter translates; core keeps returning them unchanged.
- Longer Dutch labels can break the control-height and overflow rules; LNG-006 runs those rules in Dutch.
