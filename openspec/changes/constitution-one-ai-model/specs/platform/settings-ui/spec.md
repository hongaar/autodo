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
- **WHEN** a user presses `Change` on its row
- **THEN** a sheet SHALL open with its address, server and port filled in and an empty password field, and the stored password SHALL NOT be in the answer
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

### Requirement: CFG-012 Privacy
Privacy SHALL say this month's AI cost against the monthly limit (LLM-008), show *Hide names first* (RED-011) with its state and a way to change it in Connections, say that identifiers such as IBANs are always hidden (RED-001), list what was sent last, and list what never leaves this computer. It SHALL name the chosen model and whether it is on this computer.

#### Scenario: CFG-012.a Cost against the limit
- **GIVEN** a monthly limit of `10.00` and `3.12` spent this calendar month
- **WHEN** a user opens Privacy
- **THEN** it SHALL state 3.12 of 10 spent, and that at the limit autodo stops sending and says so on Today

#### Scenario: CFG-012.b The masking switch
- **GIVEN** a chosen online model `model-a`
- **WHEN** a user opens Privacy
- **THEN** it SHALL say that `model-a` runs online, show *Hide names first* as on, and say that identifiers are always hidden, whatever the switch says

#### Scenario: CFG-012.c What was sent, without the text
- **GIVEN** a cloud call of the workload `mail.summarise` that sent the fields `subject` and `body`, with 6 entities masked
- **WHEN** a user unfolds it in "What was sent last"
- **THEN** it SHALL show the time, the task in words, the fields sent and the count of masked items, and SHALL NOT show any input or output text

### Requirement: CFG-025 Which AI shall I use
When no model is chosen after the mail question, First run SHALL ask which AI to use, offering a runtime found on this computer (CON-013), signing in with OpenRouter (CON-017), a guided key (CON-018), and "Not now". It SHALL end with a model picked from the service's list (CON-016). When a model is chosen and reachable, the question SHALL NOT be shown.

#### Scenario: CFG-025.a A runtime on this computer
- **GIVEN** no AI service and a fake runtime answering on port `11434` as `host.docker.internal`, listing the model `small-local`
- **WHEN** First run reaches the question, the user picks the runtime found here and then `small-local`
- **THEN** a service with base URL `http://host.docker.internal:11434/v1` SHALL be saved, `ai.model` SHALL name `small-local`, and the question SHALL show "Connected"

#### Scenario: CFG-025.b Not asked when there is one
- **GIVEN** a chosen, reachable model
- **WHEN** a user answers the mail question
- **THEN** First run SHALL go to the backup question, and the progress SHALL show six questions

#### Scenario: CFG-025.c Signing in from first run
- **GIVEN** no AI service and a fake OpenRouter that approves the sign-in
- **WHEN** the user picks OpenRouter, signs in and picks a model
- **THEN** an `openrouter` service SHALL be saved, `ai.model` SHALL name the picked model, and the question SHALL show "Connected"
