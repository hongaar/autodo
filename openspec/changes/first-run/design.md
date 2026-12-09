## Context

Slice 10 of the redesign (#177, #204), on the branch `redesign` (docs/redesign/push.md). Drawn in
`docs/redesign/screens.md` §10; state logic and sentences in `docs/redesign/prototype/firstrun.js`. The base
change (`redesign-base`, PR #207) serves the new frontend under `/next/` when `AUTODO_NEXT_UI=1`, and leaves the
login and setup in the new look to this slice.

Today a fresh instance goes: `/setup` (token, fresh or existing, machine and language, first user, recovery sheet),
then `/welcome/cloud` and `/welcome/updates` logged in, then Home with Getting started (UIX-014).

## Goals / Non-Goals

**Goals**
- The steps before login, the login, and First run in the new look, with the existing rules for the vault, the
  token and logging in.
- One question per screen, every answer stored when it is given, so leaving halfway loses nothing.
- A first report that shows real work.

**Non-Goals**
- New ways to connect: no sign-in at a mail provider and no Dropbox driver (owner's answers 3 and 4). The
  readable papers folder itself is the change `papers-folder`; First run only asks the question.
- The weather word itself: it is Today's (#198). The report asks Today's API for it.
- The trust levels and their meaning (#199).

## Decisions

**Two parts, one look.** "Set up this computer" runs before anyone is logged in, on the setup cookie of
CTR-008, and keeps CFG-001's rule that nothing is written before the recovery sheet is confirmed. Its endpoints
(`/api/firstrun/setup/...`) are the only `/api` routes that answer without a session; they answer `404` once the
instance is claimed. First run runs logged in. Both are the screen folder `firstrun`.

**State of First run.** One row per instance in the database: the user it is for, the steps answered or skipped,
and whether the report was reached. `GET /api/firstrun` returns it; the shell sends that user to First run on
login while it is not done (CFG-022). The answers themselves are not kept there: they are the settings (#203),
the mail and model connections and the cloud storage, so the Back office and Settings show them at once.

**Endpoints** (contract `api/contracts/firstrun.py`):

| Method and path | What |
|---|---|
| `GET /api/firstrun` | steps, which are answered or skipped, which comes next, whether a model is reachable |
| `PUT /api/firstrun/you` | `you.name`, `you.language` |
| `POST /api/firstrun/mail`, `POST /api/firstrun/mail/skip` | test and save a mail connection with a preset (CON-010, CON-011) |
| `POST /api/firstrun/model`, `POST /api/firstrun/model/skip` | the runtime found here, or a model with a key (CON-001, CON-013) |
| `POST /api/firstrun/backup`, `GET /api/firstrun/backup`, `POST /api/firstrun/backup/skip` | start the provider sign-in of STO-006 and follow it |
| `PUT /api/firstrun/papers`, `POST /api/firstrun/papers/skip` | `papers.copy_to` with its confirmation (ARC-016, change `papers-folder`) |
| `PUT /api/firstrun/trust` | the trust level, through the settings store |
| `PUT /api/firstrun/updates` | the release check answer (REL-017) |
| `POST /api/firstrun/report`, `GET /api/firstrun/report` | start the first mail check and follow its counts |

They call the existing services (connections, storage, releases, settings store, jobs); the web adapter holds no
logic (P6).

**The first report** starts the mail job once and reads its counts as it runs: mails read, put away, papers
filed, and cards that need the user. Each line appears when its count is final, at least 0.75 s apart so they
can be read (the prototype's timing). The weather word comes from `GET /api/today` (#198) after the job ends, or
after 60 seconds with what is known by then; the rest goes on in the background and shows on Today. A failing
model or mailbox gives the word Today gives for it (Foggy).

**The AI question** appears when `GET /api/firstrun` says no model is reachable (LLM-005): no connection, or none
answering. It offers the first runtime found by CON-013's search (Ollama, LM Studio), else the CON-001 form.

**Data that leaves the machine.** Only what the user starts: the mail connection to its server, the provider
sign-in for cloud storage, the readable papers copy to the drive when picked, a model test, and the release check after Keep on. All through their existing
adapters and declared hosts.

## Risks / Trade-offs

- **Joins.** The trust level needs #199's setting, the settings need #203's store, the weather word needs #198's
  Today. Wave 1 builds against their contracts with the synthetic world's mocks; wave 2 joins them.
- **The first mail check can be slow** on a large mailbox or a slow local model. The 60-second limit keeps First
  run short; the report then says the rest comes in on Today.
- **Two setups until the switch-over.** With the new frontend on, both `/setup` and `/next/setup` can claim the
  instance; whichever finishes first wins, and the other answers `404`, as CTR-008 already ensures for one.
