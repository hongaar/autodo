## Why

A new instance today goes through the setup wizard and then lands on Home with a `Getting started` list
(UIX-014) that sends the person to four different pages. The redesign (#177) replaces this with First run: the
look at full strength, one question per screen, and a first report at the end, so the person sees autodo work
within about two minutes. Issue #204, slice 10 of the redesign; it answers #58. The base change leaves the login
page and the setup in the new look to this slice.

## What Changes

- **Setting up this computer, in the new look**: the steps before anyone can log in (setup token, start fresh or
  use existing data, name of this computer and language, your login, the recovery sheet) move to the new
  frontend with the rules of CFG-001 and CTR-008 unchanged. Using existing data still ends on Today, without
  First run.
- **One area to start with**: a fresh instance gets exactly one area, `Household`, renamable later in Settings.
  First run asks nothing about areas; areas are a flat list (owner's decision, 2026-12-09).
- **The login page in the new look**, with the rules of USR-004 and USR-005 unchanged.
- **First run**, after setting up a fresh instance, for the person who set it up: a hello screen, then one
  question per screen, then the first report. Progress is one dash per question on a phone and a list of steps in the blue
  panel on a wide screen. "Back" keeps every answer.
  1. What shall I call you? The name, and the language picked during setup, which can still change.
  2. Which mail shall I read? A mailbox with the existing presets. "Not now" skips it.
  3. Where shall I keep a backup? Cloud storage, as STO-006. "Not now" skips it.
  4. Where shall I keep your papers? A readable copy in the drive just connected for the backup, or in a folder
     on this computer (change `papers-folder`). "Not now" keeps them only inside autodo.
  5. How much shall I do on my own? The three levels of #199, "I act when I am sure" picked.
  6. Shall I look for new versions? The release check of REL-017, Keep on picked.
  - When no AI model is reachable, one question comes between 2 and 3: Which AI shall I use?
- **The first report**: three lines appear one by one as autodo reads the mailbox for the first time, then the
  weather word of Today and "Open Today". Without a mailbox the word is "Foggy", with "Connect a mailbox first".
- **API** under `/api/firstrun` (contract `api/contracts/firstrun.py`, screen folder `firstrun`), with the base's
  conventions. Every answer is stored as it is given, through the settings store (#203) and the existing
  connection and cloud storage services.
- The old wizard, `/welcome/cloud`, `/welcome/updates` and Getting started (UIX-014) stay as they are until the
  switch-over (#205).

## Questions for the owner

Answered by the owner in the project thread on 2026-12-09 (recorded on PR #209): 1, 3, 4 and 5 as recommended;
for 2, amend P1 for a readable folder, which is the change `papers-folder`. The questions as they were asked:

1. **Your login and the recovery sheet.** The prototype starts at Hello. The vault needs a first user with a
   password and a confirmed recovery sheet before anything is stored (CFG-001, VLT-006). *Recommended:* keep them
   as the short "Set up this computer" steps before First run, in the new look. *Other:* fold them into First run.
2. **"Where shall I keep your papers?"** It offers a readable folder in the cloud storage or on this computer.
   P1 says anything autodo stores outside its own state is encrypted first, and P8 makes the encrypted cloud copy
   the only backup. *Recommended:* drop the question; papers live in autodo, and their copy goes with the backup.
   Its place is taken by the release check, which P1 and REL-017 require to be asked on first run. *Other:* amend
   P1 first, as its own change.
3. **"Sign in at Gmail."** autodo reads mail over IMAP with an app password (CON-008, CON-011); signing in at the
   provider would be a new kind of connection and new outbound hosts. *Recommended:* the question uses the
   existing presets (Gmail, Proton Bridge, another server) and asks for the address and app password in place,
   with the preset's help. *Other:* a separate full-lane change for sign-in at the provider.
4. **Dropbox.** There is no Dropbox driver. *Recommended:* offer Google Drive and Proton Drive; Dropbox appears
   when a driver exists. *Other:* a Dropbox driver first, as its own change (new outbound host).
5. **An AI model.** Without one, autodo cannot read the mail, so the first report would be "Foggy" for everyone
   who has no model yet. *Recommended:* the extra question "Which AI shall I use?" appears only when no model is
   reachable, offering the runtime found on this computer (CON-013) or adding one with a key (CON-001), with
   "Not now". *Other:* leave it out, and let the report say Foggy with "Connect an AI model".

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `platform/settings-ui`: ADDED CFG-020 to CFG-030, setting up, logging in and First run in the new frontend.

## Scenario IDs

| Requirement | Scenarios | Change |
|---|---|---|
| CFG-020 Setting up this computer in the new look | CFG-020.a, .b, .c | added |
| CFG-021 Logging in, in the new look | CFG-021.a | added |
| CFG-022 First run comes once | CFG-022.a, .b, .c | added |
| CFG-023 What shall I call you | CFG-023.a | added |
| CFG-024 Which mail shall I read | CFG-024.a, .b | added |
| CFG-025 Which AI shall I use | CFG-025.a, .b | added |
| CFG-026 Where shall I keep a backup | CFG-026.a, .b | added |
| CFG-027 How much shall I do on my own | CFG-027.a | added |
| CFG-028 Shall I look for new versions | CFG-028.a, .b | added |
| CFG-029 The first report | CFG-029.a, .b | added |
| CFG-030 Where shall I keep your papers | CFG-030.a, .b, .c | added |

No scenario is modified or removed. CFG-001, REL-017's wizard step and UIX-014 describe the old UI and stay until
the switch-over (#205) removes or renames them.

## Constitution check

- **P1:** the release check sends nothing until it is kept on in question 6. A readable copy of the papers is
  made only after the person picked a place and was told it is not encrypted, as amended by `papers-folder`.
- **P8, P14:** cloud storage is connected in the UI by signing in at the provider (STO-006); it stays optional
  and its "Not now" keeps the warning of STO-005.
- **P3, P16:** the trust question sets only what #199 allows; irreversible actions keep asking.
- **P5:** a model added in First run goes through CON-001 and the redaction rules like any other.
- **P2, VLT:** no password, app password or key is returned by the API after it is saved (CON-003); the recovery
  sheet is never stored.
- Violates none, with the owner's answers and the P1 amendment of `papers-folder` applied first.

**No new outbound host and no new LLM egress.** Mail, cloud storage, models and the release check use the hosts
their connections already declare.
