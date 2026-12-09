## Context

Slice 9 of the redesign (#177, #203), built on the branch `redesign` (docs/redesign/push.md). The views are
drawn in `docs/redesign/screens.md` §9 and guidelines §7; their state logic and sentences are in
`docs/redesign/prototype/settings.js`, which has 24 made-up settings. This change decides the real ones.

Today settings live in three places: `InstanceSettings` in `/state/settings.json` (name, language, LAN, host
names, cloud, release check), readable while the vault is locked; the workload defaults (LLM-016) and the
autonomy counters in the encrypted database; and the theme per user in the database.

## Goals / Non-Goals

**Goals**
- One registry of definitions, one way to read, validate, set, reset and audit, whatever the backing.
- The text form, checked and applied all at once.
- The three views and "Change how this works" in the new frontend.

**Non-Goals**
- Moving where values are kept. A setting that must be readable before login (LAN, host names, language) stays
  in `/state`; the rest stays in the database. The store hides the difference.
- Settings per mailbox and per workload. They stay with their thing in the Back office (Connections), reached
  from it. Per-area settings are in the store (below).
- Secrets. Never settings (SET-010).
- The meaning of settings owned by other slices: the trust level and undo window (#199), "soon" and Tomorrow
  (#198), paper colours (#197). Those slices register their definitions; this change gives them a place.

## Decisions

**Core registry, adapter backings.** `core/settings/` holds the definitions, the types and their validation, the
text writer and checker, and the store service, with no adapter import (P6). Each definition names a backing
port: `InstanceFile` (the existing `/state` settings, written atomically as today) or `Database` (a
`settings(scope, user, key, value)` table in the encrypted database, created by a migration). Values are stored
only when changed; a missing row means the default, so a new default in a later version reaches every
unchanged setting (SET-002.b).

**A setting is registered by the module that owns it.** Each module contributes its definitions the way it
contributes jobs and tools today, so another slice adds a setting without editing a shared list. The text keeps
definition order: groups in a fixed order (You, Areas, Trust, Today, Mail, Papers, Money, AI and privacy,
Updates, This computer, Look), then registration order inside a group.

**Per-area settings** (areas are a flat list; a fresh instance has one, `Household`) are a definition with the scope `area`, written as `areas.<area>.<name>`, where `<area>`
is the area's key: its name in lowercase with dashes, made unique. The key is data, not a fixed name (P11), and
follows a rename; the text explains this in its header comment. The paper colour of #197 is such a setting,
backed by the scope's `stock` column of the base change (D8).

**The first list.** Keys as the text shows them; the old pages edit the same values (SET-006):

| Group | Key | Type, default | Today |
|---|---|---|---|
| You | `you.name` | text, the user name; user | new |
| You | `you.language` | choice `en`/`nl`, `en`; instance | LNG-001 |
| Mail | `mail.check_minutes` | whole number 5–120 minutes, 15 | `/mailboxes/interval` |
| Papers | `papers.inbox_area` | choice of areas, none | INB, `/inbox/default-scope` |
| Money | `money.exchange_rates` | switch, off | FX, `/exchange-rates/enabled` |
| AI and privacy | `ai.monthly_limit` | amount, none | LLM-008 |
| AI and privacy | `ai.currency` | choice, `USD` | LLM-008 |
| AI and privacy | `ai.hide_names` | switch, on | RED-004 |
| AI and privacy | `ai.without_local_masking` | choice `wait`/`send`, `wait` | LLM-007 |
| AI and privacy | `ai.mode`, `ai.threshold`, `ai.judge_rate`, `ai.thinking` | as LLM-016 | LLM-016 |
| Trust | `trust.raise_after` | whole number, 10 | AUT-006 |
| Trust | `trust.step_down_undos`, `trust.step_down_window` | whole numbers, 3 and 10 | AUT-007 |
| Updates | `updates.release_check` | switch, off until answered | REL-017 |
| Updates | `updates.channel` | choice `stable`/`next`, `stable` | REL-021 |
| This computer | `computer.name` | text 1–64 | USR-008 |
| This computer | `computer.lan` | switch, off | CTR-005 |
| This computer | `computer.hostnames` | list of host names, empty; restart | CTR-004 |
| Look | `look.night_shift` | choice `follow_device`/`always`/`never`; user | UIX-006 |
| Look | `look.text_size` | choice `normal`/`large`; user | new |
| Look | `look.motion` | switch, on; user | new |

Apply checks this list against the code and adds any instance- or user-wide setting the old pages edit that it
misses; SET-006.a's test walks the old settings forms to find them.

**The short list.** Sentences come from the frontend's text catalogue, one per setting key; a group is drawn
when at least one of its sentences has a registered setting (CFG-016.c). Its first contents: `you.name` with
`you.language`, the area papers, the trust level and undo window, "soon" and Tomorrow, the three Look settings,
and `ai.monthly_limit`. The owner confirmed "about a dozen" in the prototype; plan.md lists the exact choice as
open, so the list is a text-catalogue decision that can change without a spec change.

**The API** (`api/settings.py`, contract `api/contracts/settings.py`, screen folder `settings`):

| Method and path | What |
|---|---|
| `GET /api/settings` | every definition with its value and `changed`, and the revision |
| `PUT /api/settings/{key}` | set one value; `422` with a SET-003 code |
| `DELETE /api/settings/{key}` | reset |
| `GET /api/settings/text` | the text and its revision |
| `POST /api/settings/text/check` | `{text}` → wrong lines and the number of changes; stores nothing |
| `PUT /api/settings/text` | `{text, revision}` → applied, or `422` with the wrong lines, or `409 stale` |

The revision is a counter in the database, raised by every change of any value. Errors follow API-003: codes and
numbers, never sentences.

**Text format.** UTF-8, `\n` line ends, `key = value` with spaces around `=` optional, `#` only at the start of a
line (a `#` inside a value is part of it). Text values are written as they are, trimmed; a value cannot hold a
line break. Amounts use a dot as decimal separator in the text, whatever the language, so a text can be pasted
between instances.

**Old pages.** CFG-003's page, the workloads defaults, the autonomy counters, the mail interval, the inbox's
default area, the exchange rates switch and the theme switch call the store instead of their own code. Their
look and behaviour do not change; their audit entries take the store's form (key, old, new).

**Data that leaves the machine.** None.

## Risks / Trade-offs

- **Two backings.** Instance-file settings and database settings save in two steps. A text save writes the
  database values in one transaction and then the instance file atomically; if the second fails, the first is
  rolled back. A test covers it.
- **Area keys from names.** A rename changes a key, so a text saved before a rename refers to a key that no
  longer exists; that line is reported as `unknown_key` with the new key as suggestion, and nothing is applied.
- **Migration.** Existing values are read where they are and only marked changed when they differ from the
  default (SET-006.b); no value is moved between `/state` and the database.
