## MODIFIED Requirements

### Requirement: CFG-011 Connections
Connections SHALL list mailboxes, bank accounts, the AI part, AI services, and papers and backups. Each row SHALL have a state word and at most one action of its own. The AI part SHALL show the chosen model (LLM-020), searching by meaning (LLM-021) and *Hide names first* (RED-011), each On or Off where it can be off. Adding, changing and choosing SHALL open in a side sheet, never in the rows. A stored password or key SHALL never be shown or sent to the browser. An empty group SHALL say so.

#### Scenario: CFG-011.a A mailbox that needs you
- **GIVEN** the mail connection `studio@example.com` whose last sign-in was refused
- **WHEN** a user opens Connections
- **THEN** its row SHALL say "Needs you" with the one action "Sign in again", and the other mailbox SHALL say "Fine" with no action

#### Scenario: CFG-011.b Adding from a button
- **WHEN** a user presses "Add a mailbox" and then "Add an AI service"
- **THEN** each SHALL open its sheet: the mailbox one with the presets of CON-011, the AI one offering OpenRouter (CON-017), Anthropic and OpenAI (CON-018), and LM Studio and Ollama found on this computer (CON-013), and no form SHALL be shown before its button is pressed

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
- **WHEN** a user presses `Change` on its row and then `Change the sign-in`
- **THEN** a sheet SHALL open with its address, server and port filled in and an empty password field, and the stored password SHALL NOT be in any answer
- **AND WHEN** the user changes the server and saves with the password field empty
- **THEN** the mailbox SHALL keep its password, use the new server, be tested again, and the audit log SHALL record the change

#### Scenario: CFG-011.f Changing an AI model
- **GIVEN** an `anthropic` service with a key
- **WHEN** a user presses `Change the key` on its row and pastes a new key that the fake provider accepts
- **THEN** the service SHALL use the new key, the old key SHALL keep working until the new one checks out, no key SHALL be in any answer, and the audit log SHALL record the change

#### Scenario: CFG-011.g No bank yet
- **GIVEN** no ledger account
- **WHEN** a user opens Connections
- **THEN** the Bank group SHALL say that a bank statement put in Papers is read, and that connecting a bank directly comes later

#### Scenario: CFG-011.h A copy that failed
- **GIVEN** cloud storage whose last sync failed
- **WHEN** a user opens Connections
- **THEN** papers and backups SHALL say "Needs you" with the one action `Try again`, which starts the sync

#### Scenario: CFG-011.i Choosing the model
- **GIVEN** the services `Anthropic` with `model-a` and `model-b` priced from the price list, and `LM Studio` on this computer with `chat-7b` and `embed-small`
- **WHEN** a user presses `Choose another model` and picks `chat-7b`
- **THEN** the sheet SHALL have offered the three chat models grouped by service, `chat-7b` marked as on this computer and free and the others with their price; the model row SHALL then name `chat-7b`; and the sheet for searching by meaning SHALL offer only `embed-small`

#### Scenario: CFG-011.j A service's own models
- **GIVEN** `LM Studio` on this computer with `chat-7b` and `embed-small`
- **WHEN** a user presses `Its models` on the LM Studio row
- **THEN** a sheet SHALL list `chat-7b` under "For my work" and `embed-small` under "For searching by meaning", each with `Use this` or "In use"

#### Scenario: CFG-011.k Searching by meaning off
- **GIVEN** a chosen embedding model
- **WHEN** a user presses `Turn off` on the searching-by-meaning row
- **THEN** the row SHALL say Off and that Find looks for words only, `ai.embedding_model` SHALL be empty, and `Turn on` SHALL open the sheet to choose one

## ADDED Requirements

### Requirement: CFG-033 A mailbox's details
`Change` on a mailbox SHALL open its details sheet: its sign-in, its server's certificate when no public authority signed it (CON-009), the links to its own web mail, on or off (CON-016), `Tidy this mailbox` with its settings (CON-012) and `Bring in older mail` (MIN-006), each saved on its own. A mailbox whose certificate is not trusted yet, or changed, SHALL say "Needs you" with the one action `Check the certificate`.

#### Scenario: CFG-033.a A certificate to trust
- **GIVEN** a test IMAP server with a self-signed certificate, added as the mailbox `home@example.com`
- **WHEN** a user opens Connections
- **THEN** its row SHALL say "Needs you" with the one action `Check the certificate`, which opens a sheet showing the certificate's SHA-256 fingerprint
- **AND WHEN** the user presses `Trust it`
- **THEN** the mailbox SHALL be checked again and say "Fine", and the audit log SHALL record who trusted which fingerprint

#### Scenario: CFG-033.b Links to the web mail
- **GIVEN** a mailbox added with the `Proton Bridge` preset, and one added with `Other IMAP server`
- **WHEN** a user opens each one's sheet
- **THEN** the first SHALL show `Links to Proton Mail`, On, with `Turn off`, and offer no other web mail; the second SHALL show no web mail at all
- **AND WHEN** the user presses `Turn off` on the first
- **THEN** it SHALL say Off with `Turn on`

#### Scenario: CFG-033.c Tidying a mailbox
- **GIVEN** a mailbox whose server has no mailbox with the attribute `\Archive`, with the completed folder `\Archive`
- **WHEN** a user presses `Turn on` on `Tidy this mailbox` in its sheet
- **THEN** it SHALL stay Off and say that the folder for done mail was not found on the server
- **AND WHEN** the user sets the completed folder to `Done`, which exists on the server, and turns it on
- **THEN** it SHALL say On, and the audit log SHALL record it

#### Scenario: CFG-033.d Bringing in older mail
- **GIVEN** a mailbox whose `INBOX` holds 12 messages from the last 30 days and 8 older ones, none imported
- **WHEN** a user presses `Bring in older mail` in its sheet, enters 30 days and presses `Count them`
- **THEN** the sheet SHALL say 12 mails and their total size, and nothing SHALL be imported yet
- **AND WHEN** the user presses `Bring them in`
- **THEN** the backfill SHALL be confirmed for 30 days (MIN-006.b), and the sheet SHALL say the mails are being brought in
