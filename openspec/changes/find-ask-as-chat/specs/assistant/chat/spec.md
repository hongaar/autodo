## ADDED Requirements

### Requirement: CHT-022 Live steps
While an answer runs, Find SHALL show its steps as they happen, one line each: hiding names (LLM-014), each tool
call with a one-line summary of what it did or found (CHT-003), and that the model is thinking. The tool steps
SHALL be kept with the reply. Once the reply is shown, the steps SHALL be folded under "How I found this", and
opening it SHALL list them again, also when the conversation is opened later.

#### Scenario: CHT-022.a Steps in the order they happen
- **GIVEN** a chosen online model whose first answer calls `search.find` for `eneco` and whose second answer replies `Found 2 items`
- **WHEN** a user asks `What do I have from Eneco?` from Find and follows the answer
- **THEN** the answer SHALL report, in this order, that names are hidden, the `search.find` step with `2 found`, and then the reply

#### Scenario: CHT-022.b Steps are kept with the reply
- **GIVEN** the answered question of CHT-022.a
- **WHEN** the user opens it again from Asked before
- **THEN** the answer SHALL hold the `search.find` step with `2 found`

#### Scenario: CHT-022.c Find shows the steps live
- **GIVEN** a fake model that calls `search.find` and replies only after the step was shown
- **WHEN** a user asks a question in Find
- **THEN** Find SHALL show the step and a Stop button while the answer runs, and after the reply SHALL show "How I found this" in place of the steps

### Requirement: CHT-023 The model's thinking shown
When the model returns thinking text with an answer (LLM-022), Find SHALL show it under the steps while the answer
runs, folded behind "Show my thinking". Thinking text SHALL NOT be stored with the conversation.

#### Scenario: CHT-023.a Thinking reaches Find
- **GIVEN** a fake model that thinks `The bills are in Papers.` and replies `Found 2 items`
- **WHEN** a user asks a question from Find and follows the answer
- **THEN** the answer SHALL report the thinking `The bills are in Papers.` before the reply

#### Scenario: CHT-023.b Thinking is not kept
- **GIVEN** the answered question of CHT-023.a
- **WHEN** the conversation is opened again, and when the instance's database is searched for the thinking text
- **THEN** the thinking SHALL NOT be part of the answer, and SHALL NOT be found in the database

### Requirement: CHT-024 Stopping an answer
While an answer runs, its user SHALL be able to stop it. The answer SHALL end before its next model request or
tool call, keep the steps made so far, and say it was stopped. Tool calls already made SHALL stay as they were.
Only the conversation's user SHALL be able to stop it.

#### Scenario: CHT-024.a Stopped after a step
- **GIVEN** a fake model whose first answer calls `search.find` and whose second answer replies `Found 2 items`
- **WHEN** the user stops the answer after the `search.find` step was reported
- **THEN** the model SHALL have been called once, the answer SHALL say it was stopped, and it SHALL keep the `search.find` step

#### Scenario: CHT-024.b Not someone else's answer
- **GIVEN** an answer of `alex` that is running
- **WHEN** `sam` asks to stop it
- **THEN** it SHALL be refused and the answer SHALL go on

#### Scenario: CHT-024.c Stop in Find
- **GIVEN** a fake model that calls `search.find` and would then reply `Found 2 items`
- **WHEN** a user asks a question in Find and presses Stop while it runs
- **THEN** Find SHALL show that it stopped, with an Ask again button, and SHALL NOT show `Found 2 items`

### Requirement: CHT-025 Asking on
Under an answer, Find SHALL offer a box to ask on in the same conversation. A follow-up SHALL be added to the
conversation and answered by `chat.respond` with the earlier questions and replies among its messages (CHT-002).
While an answer runs, the box SHALL NOT take a new question. Asked before SHALL list the conversation once, by its
first question.

#### Scenario: CHT-025.a A follow-up carries the earlier turns
- **GIVEN** the answered question `How much did I spend on energy this year?`
- **WHEN** the user asks on `And last year?`
- **THEN** the model request for it SHALL carry the first question and its reply before `And last year?`, the conversation SHALL hold both questions and both replies, and Asked before SHALL list it once

#### Scenario: CHT-025.b Asking on in Find
- **GIVEN** a question answered in Find
- **WHEN** the user types `And last year?` in the box under it and asks
- **THEN** Find SHALL show both questions, each with its own reply, in the order they were asked

## MODIFIED Requirements

### Requirement: CHT-021 Answers outlive the screen
An answer SHALL run on the server independently of the request that asked for it: asking SHALL return at once,
leaving or reloading the app SHALL NOT stop it, and asking for the conversation again SHALL give its reply once it
is there. While it runs, the app SHALL be able to follow it from its first step, also after coming back. At most
one answer SHALL run per conversation.

#### Scenario: CHT-021.a Leaving mid-answer
- **GIVEN** a fake model that calls `search.find` and then replies `Found 2 items`
- **WHEN** a user asks a question from Find and the app asks for the answer again only after the reply was made
- **THEN** the answer SHALL hold `Found 2 items`, and the model SHALL have been called twice in total

#### Scenario: CHT-021.b Coming back mid-answer
- **GIVEN** an answer that has reported its `search.find` step and is still running
- **WHEN** the app starts following it again
- **THEN** it SHALL first be told the `search.find` step, then the rest as it happens
