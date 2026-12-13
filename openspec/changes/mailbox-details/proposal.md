## Why

A mailbox's settings beyond its server and password have backend logic and tests but no screen (issue #250):
trusting a mail server's certificate (CON-009), tidying it (CON-012) and bringing in older
mail (MIN-006). Without the certificate step a mailbox behind Proton Bridge, which uses a self-signed certificate,
can never be read: its row says "Needs you", and "Sign in again" repeats the same refused check.

## What Changes

- `Change` on a mailbox opens its details sheet: signing in (with its own `Change the sign-in` form), the server's
  certificate when it needs trusting, `Tidy this mailbox` with its settings, and
  `Bring in older mail`. Each part saves on its own.
- A mailbox whose certificate is not trusted yet, or changed, says "Needs you" with the one action
  `Check the certificate`. Its sheet shows the fingerprint and `Trust it`.
- Adding a mailbox whose server shows an untrusted certificate goes on to that sheet.
- `Tidy this mailbox` turns on only when the server has the folder for done mail, and says which folder is missing.
- `Bring in older mail` counts the mails of the last N days on the server before it imports anything, and starts the
  backfill only when confirmed, optionally with `Also tidy these`.
- A mailbox's web mail is no longer a setting: it is the one its preset gives, and the link shows whenever it can. The add and change paths stop taking a web mail. The JSON API gains the endpoints for these; the rest of the backend logic is unchanged.

## Capabilities

### Modified Capabilities

- `platform/connections`: CON-016 removed; CON-022 the web mail comes from the preset and is not a setting.
- `mail/triage`: MTR-026 refers to CON-022.
- `platform/settings-ui`: CFG-011 (Connections) scenario .e moves into the new details sheet; new CFG-033 A mailbox's details.

### Scenario IDs

- Modified: CFG-011.e (Changing a mailbox: the sign-in form now sits in the details sheet), MTR-026 (text: refers to CON-022)
- Added: requirement CFG-033 A mailbox's details, with CFG-033.a (a certificate to trust), CFG-033.b (tidying refused, then turned on),
  CFG-033.c (older mail counted, then brought in); CON-022 with CON-022.a and CON-022.b
- Removed: CON-016 (CON-016.a, CON-016.b)

## Constitution check

- P2/P5 (secrets): no password is shown or sent to the browser; the fingerprint is public data of the server.
- P3/P7 (effects): tidying (moves and labels) stays off by default and needs the user to turn it on per mailbox;
  the mail effects themselves are unchanged and still go through the action log and the trust levels.
- P1/P14 (hosts): no new outbound host and no LLM egress. Counting older mail talks only to the mailbox's own
  server (MIN-001).
- Violates none.

## Impact

- API: `GET/PUT /api/office/connections/{connection}` grows; new `…/{connection}/certificate`,
  `…/{connection}/tidy`, `…/{connection}/older` (count and confirm).
- Frontend: Connections' mailbox sheet in `frontend/src/screens/office/`, its texts (en, nl), mocks and tests.
- Gallery, prototype (`docs/redesign/prototype/office.js`), `docs/ui.md` where the sheet is described.
