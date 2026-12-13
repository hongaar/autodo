## MODIFIED Requirements

### Requirement: CFG-011 Connections
Connections SHALL list mailboxes, bank accounts, AI services, and papers and backups. Each row SHALL have a state word (Fine or Needs you) and at most one action of its own. Under the AI services, one sentence SHALL say which model does everything (LLM-020) and one which model searches by meaning (LLM-021), each with a picker. Adding a mailbox or an AI service SHALL open from a button.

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

#### Scenario: CFG-011.e Which model I use
- **GIVEN** the services `Anthropic` with `model-a` and `model-b` priced from the price list, and `LM Studio` on this computer with `chat-7b` and `embed-small`
- **WHEN** a user opens Connections and picks `chat-7b` in the sentence "I use … for everything."
- **THEN** the picker SHALL have offered the three chat models grouped by service, `chat-7b` marked as on this computer and free and the others with their price, the sentence SHALL then name `chat-7b`, and the picker of searching by meaning SHALL offer only `embed-small` and "nothing"

### Requirement: CFG-012 Privacy
Privacy SHALL say this month's AI cost against the monthly limit (LLM-008), say that before anything goes online autodo hides names, addresses, email addresses, amounts and identifiers such as IBANs on this computer, always (RED-001, RED-009), list what was sent last, and list what never leaves this computer. It SHALL name the chosen model and whether it is on this computer.

#### Scenario: CFG-012.a Cost against the limit
- **GIVEN** a monthly limit of `10.00` and `3.12` spent this calendar month
- **WHEN** a user opens Privacy
- **THEN** it SHALL state 3.12 of 10 spent, and that at the limit autodo stops sending and says so on Today

#### Scenario: CFG-012.b The masking switch
- **GIVEN** a chosen online model `model-a`
- **WHEN** a user opens Privacy
- **THEN** it SHALL say that `model-a` runs online and that names, addresses, email addresses, amounts and identifiers are always hidden on this computer first, and SHALL show no switch to turn hiding off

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
