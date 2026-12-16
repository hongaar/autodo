## MODIFIED Requirements

### Requirement: CFG-011 Connections
Connections SHALL list mailboxes, bank accounts, the AI part, AI services, cloud storage, papers and backups. Each row SHALL have a state word and at most one action of its own. The AI part SHALL show the chosen model (LLM-020), searching by meaning (LLM-021) and *Hide names first* (RED-011), each On or Off where it can be off. Adding, changing and choosing SHALL open in a side sheet. A stored password or key SHALL never be shown or sent to the browser. An empty group SHALL say so.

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
- **THEN** the Cloud storage group SHALL list Google Drive with its account, and the backup row SHALL say that an
  encrypted copy is kept in Google Drive, last made at 03:00, with `Make one now` and `Change`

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
- **THEN** the Bank group SHALL say there is no bank yet, offer `Connect a bank` (CON-025), and say that a bank statement put in Papers is read too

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
