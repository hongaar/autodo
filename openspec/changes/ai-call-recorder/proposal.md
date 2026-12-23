# AI call recorder

## Why
When an AI answer is wrong or not usable, autodo keeps only its measurements and the reason, never the text. So a
prompt cannot be debugged, a model cannot be judged on what it really answered, and nobody can see whether the
name finder hid the right words. The owner asked for a way to look (#518), without filling the database or the logs.

## What Changes
- **A recorder**, off by default. A user turns it on in Privacy after being told what it keeps. It stops after 24
  hours and keeps the last 50 calls, at most 10 MB, in the memory of the running process only.
- **Look inside a call**: what was sent, with every placeholder marked and its real value one press away, what came
  back (also when it was not usable), and what was hidden and by what: a fixed rule, a known value or the name finder.
- **Try the name hiding** on a recorded call of a model on this computer: what an online service would have seen.
- **How the model does**: per task over the last 30 days, from the measurements autodo already keeps.
- The rules that no text is stored (LLM-009, LLM-022) say that they are about the database, logs and files, and name
  the recorder as the one place in memory.

## Capabilities
### New Capabilities
None.

### Modified Capabilities
- `llm/gateway`: LLM-009 and LLM-022 modified; LLM-023, LLM-024 and LLM-025 added.
- `llm/redaction`: RED-012 added.
- `platform/settings-ui`: CFG-046, CFG-047 and CFG-048 added.

## Scenarios
- **Added:** LLM-023.a to LLM-023.f, LLM-024.a to LLM-024.c, LLM-025.a, LLM-025.b,
  RED-012.a, RED-012.b, CFG-046.a to CFG-046.c, CFG-047.a
  to CFG-047.d, CFG-048.a, CFG-048.b
- **Modified:** LLM-009.b, LLM-022.d (new letter under a modified requirement)
- **Removed:** none

## Constitution check
- **P5:** payloads are not logged in plain text. The recorder is no log: nothing reaches a disk. The egress log is
  unchanged. What goes to a service, and what is hidden first, is unchanged. Development agents work on synthetic
  data only, so there is no export or "copy for an agent".
- **P1, P8:** nothing recorded reaches cloud storage or a backup. No new outbound host and no new LLM call.
- **P11:** every user can see everything, so recorded calls are open to every user. Chats are the exception that
  already exists (a user's own chats), and the recorder follows it.
- **P16:** turning it on and off is in the audit log.
- No principle changes, so the constitution stays as it is.

## Impact
The gateway hands each finished call to a recorder in `core/llm`. The Privacy screen, its API contract, `/gallery`,
the guidelines, the prototype, and the docs for users about AI models change. No stored schema changes.
