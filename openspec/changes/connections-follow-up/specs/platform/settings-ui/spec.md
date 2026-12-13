## MODIFIED Requirements

### Requirement: CFG-011 Connections
Connections SHALL list mailboxes, bank accounts, AI models, and papers and backups. Each row SHALL have a state word (Fine or Needs you) and at most one action of its own. Adding a mailbox or an AI model SHALL open from a button, and a mailbox or AI model already there SHALL be changed from its row in the same form, filled in. A stored password or key SHALL never be shown or sent to the browser. A group with nothing in it SHALL say so in a sentence.

#### Scenario: CFG-011.a A mailbox that needs you
- **GIVEN** the mail connection `studio@example.com` whose last sign-in was refused
- **WHEN** a user opens Connections
- **THEN** its row SHALL say "Needs you" with the one action "Sign in again", and the other mailbox SHALL say "Fine" with no action

#### Scenario: CFG-011.b Adding from a button
- **WHEN** a user presses "Add a mailbox" and then "Add an AI model"
- **THEN** each SHALL open the form for it in a sheet, with the presets of CON-011, which find a service on this computer (CON-013), and no form SHALL be shown before its button is pressed

#### Scenario: CFG-011.c Papers and backups
- **GIVEN** cloud storage on a fake Google Drive, last synced today at 03:00
- **WHEN** a user opens Connections
- **THEN** papers and backups SHALL say that the data is kept on this computer with an encrypted copy in Google Drive, last made at 03:00, with `Make one now`

#### Scenario: CFG-011.d The bank
- **GIVEN** a ledger account `Fakebank, current account` whose last statement file is from 8 December
- **WHEN** a user opens Connections
- **THEN** the bank row SHALL name it, say that statements come in as files and that autodo can only look, and give the date of the last statement

#### Scenario: CFG-011.e Changing a mailbox
- **GIVEN** the mail connection `studio@example.com` on `imap.example.com`
- **WHEN** a user presses `Change` on its row
- **THEN** a sheet SHALL open with its address, server and port filled in and an empty password field, and the stored password SHALL NOT be in the answer
- **AND WHEN** the user changes the server and saves with the password field empty
- **THEN** the mailbox SHALL keep its password, use the new server, be tested again, and the audit log SHALL record the change

#### Scenario: CFG-011.f Changing an AI model
- **GIVEN** an online AI model with an API key
- **WHEN** a user changes its model name and saves with the key field empty
- **THEN** the connection SHALL use the new model and keep its key, the key SHALL NOT be in any answer, and the audit log SHALL record the change

#### Scenario: CFG-011.g No bank yet
- **GIVEN** no ledger account
- **WHEN** a user opens Connections
- **THEN** the Bank group SHALL say that a bank statement put in Papers is read, and that connecting a bank directly comes later

#### Scenario: CFG-011.h A copy that failed
- **GIVEN** cloud storage whose last sync failed
- **WHEN** a user opens Connections
- **THEN** papers and backups SHALL say "Needs you" with the one action `Try again`, which starts the sync
