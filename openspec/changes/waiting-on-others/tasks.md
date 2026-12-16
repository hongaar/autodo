# Tasks

## 1. Store and parse
- [ ] 1.1 Keep In-Reply-To and References on a mail; `mail_wait` table and store calls

## 2. The wait
- [ ] 2.1 `mail.awaits_reply` workload with its eval set; tests MTR-036.a-d
- [ ] 2.2 An answer ends the wait and closes the follow-up; tests MTR-037.a-d
- [ ] 2.3 Follow-up todo after `mail.follow_up_days`; the setting; tests MTR-038.a-c
- [ ] 2.4 Sent swept by default; test CON-008.d

## 3. Mail API and screen
- [ ] 3.1 The `waiting` folder, They answered, No answer needed, Undo; tests MTR-021.a, MTR-039.a-c
- [ ] 3.2 The Waiting tab on the Mail screen, gallery; e2e for MTR-039.c

## 4. Finish
- [ ] 4.1 Run `uv run python -m tools.gate`; every gate passes
