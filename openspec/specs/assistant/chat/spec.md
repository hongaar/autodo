# assistant/chat Specification

## Purpose

Asking in Find or ask as a conversation in an area: the assistant answers with the area's context, uses read
tools freely and acting tools within autonomy, shows its steps and the model's thinking while it works, can be
stopped and asked on, and asks the user questions when it notices a gap.

## Requirements

### Requirement: CHT-001 Conversations are kept
Each question asked (CHT-017) SHALL start a conversation, an item in its area (SCP-006) kept with its messages.
A conversation SHALL be found again only by its user (SRH-010) and listed under Recent chats (CHT-019).

#### Scenario: CHT-001.a The panel follows the page's scope
- **GIVEN** the areas `Household` and `Example BV`
- **WHEN** a user asks a question from Find with `Example BV` in view
- **THEN** the conversation SHALL belong to `Example BV`, and the model request SHALL carry the effective
  context of `Example BV`

#### Scenario: CHT-001.b Conversations are kept
- **GIVEN** a question asked in Find in `Household` and its answer
- **WHEN** the user opens it again from Recent chats
- **THEN** the question and the answer SHALL be shown

### Requirement: CHT-002 The chat.respond workload
The `chat.respond` workload (with tools; sent to the chosen model, LLM-020) SHALL answer chat messages. Its request SHALL carry the scope's effective context, the newest messages that fit its context size, and the read tools and acting tools not `off` in the scope, each with name, description and input schema. Its answer SHALL be a reply, a list of tool calls and a confidence.

#### Scenario: CHT-002.a The workload is declared
- **WHEN** the workloads are listed
- **THEN** they SHALL include `chat.respond` as using tools

#### Scenario: CHT-002.b Tools that are off are not offered
- **GIVEN** `example.tag` at `off` in `Household` and `example.search` registered as a read tool
- **WHEN** a message is sent in a `Household` conversation
- **THEN** the request SHALL offer `example.search` and SHALL NOT offer `example.tag`

### Requirement: CHT-003 Tools in chat
Tool calls in an answer SHALL run in order. Read tool results SHALL go back to the model in a next request, at most 4 requests per user message; at the limit, the last reply SHALL end with a note that the assistant stopped. Acting tool calls SHALL go through autonomy (AUT-004, AUT-005) with the reply as reason, and the conversation SHALL keep what became of each with a link to its action. Invalid input SHALL be returned to the model as an error, with no effect.

#### Scenario: CHT-003.a A read tool's result goes back to the model
- **GIVEN** a fake model that first calls `example.search` and then replies `Found 2 items`
- **WHEN** a user asks a question
- **THEN** the second request SHALL contain the tool's result, and the reply SHALL be `Found 2 items`

#### Scenario: CHT-003.b Acting tools follow autonomy
- **GIVEN** `example.tag` at `suggest` in `Household`, and a fake model that calls it and replies `I proposed a tag`
- **WHEN** a user asks a question with `Household` in view
- **THEN** a proposal SHALL be recorded with the reply as its reason, nothing SHALL be applied, the tool's step SHALL say `proposed` and link to the proposal, and the reply text SHALL be `I proposed a tag`

#### Scenario: CHT-003.c The request limit
- **GIVEN** a fake model that calls `example.search` in every answer
- **WHEN** a user asks a question
- **THEN** the model SHALL be called 4 times, and the reply SHALL be the last one with the note that the assistant stopped

### Requirement: CHT-006 Questions from the assistant
Workloads and tools SHALL be able to raise a question in a scope, with a text and optionally the item it is about. Open questions SHALL be cards on Today (BRF-010). Answering one SHALL open a conversation in its scope that starts with the question and the item, and close the question. A user SHALL be able to dismiss a question, which SHALL be recorded as an episode `ignored`.

#### Scenario: CHT-006.a Answering a question
- **GIVEN** the open question `Is Example Supplies a supplier of Example BV?` in `Example BV`
- **WHEN** `alex` answers it on Today with `Yes`
- **THEN** a conversation in `Example BV` SHALL start with the question and the answer, and the question SHALL no longer be open

#### Scenario: CHT-006.b Dismissing a question
- **WHEN** `alex` drops an open question with `This isn't for me`
- **THEN** it SHALL no longer be open, and its scope SHALL get an episode `ignored` naming it

### Requirement: CHT-016 Subjects in the chat context
After the scope's effective context, a `chat.respond` request SHALL list the subjects of the instance that are not merged, each with its name, kind, scope and id: those of the conversation's scope first, then the rest by scope and name. The list SHALL hold at most 50 subjects and SHALL be left out first when the request is over the context size.

#### Scenario: CHT-016.a Subjects in the chat context
- **GIVEN** the areas `Household`, `Garden` and `Example BV`, the subject `my car` of kind `car` in `Household`, `Old shed` of kind `building` in `Garden` and `Office van` of kind `car` in `Example BV`, no reachable local model and a reachable cloud model
- **WHEN** a message is sent in a `Household` conversation
- **THEN** the cloud model's context SHALL list, in this order, a placeholder for `my car` with kind `car`, scope `Household` and its id, one for `Office van` with kind `car`, scope `Example BV` and its id, and one for `Old shed` with kind `building`, scope `Garden` and its id, and SHALL NOT contain any of the three names

### Requirement: CHT-015 Plain replies
The instructions of `chat.respond` SHALL tell the model to answer in plain, everyday language, to refer to things by their names, and never to mention tool names, ids or placeholders in its reply. The `chat.respond` eval set SHALL hold, for each core tool offered in chat, a case whose message names a known subject and lists it as a known value (MSC-008).

#### Scenario: CHT-015.a The instructions ask for plain replies
- **WHEN** the `chat.respond` workload is declared and its eval set is loaded
- **THEN** its instructions SHALL ask for plain language and forbid tool names, ids and placeholders in the reply, and the eval set SHALL hold a case with a known value for each of `subject.find`, `subject.read`, `memory.search`, `fact.add` and `fact.remove`

### Requirement: CHT-017 Asking from Find
A question asked from Find SHALL start a conversation (CHT-001) in the area in view, or with all areas in view in the default area, with the question as its first message, answered by `chat.respond` with the tools of CHT-003. The read tools SHALL search every area the user can see. The answer SHALL be shown as prose (CHT-015) with safe Markdown: paragraphs, lists, bold, inline code and links within the app; other markup, HTML included, SHALL show as text.

#### Scenario: CHT-017.a A question answered
- **GIVEN** a fake model for `chat.respond` that calls `search.find` for `eneco` and replies `You spent € 1.612,40 on energy so far this year.`
- **WHEN** `alex` asks `How much did I spend on energy this year?` from Find with all areas in view
- **THEN** a conversation of `alex` SHALL hold the question and the reply, in the default area `Household`, and Find SHALL show the reply

### Requirement: CHT-018 Where I got this
A `chat.respond` answer SHALL be able to name the items it used, by id. Find SHALL show them under the answer,
leaving out any id that was not in the answer's context or a tool result of that answer. When an answer names no
item, Find SHALL show none and SHALL NOT invent any. A source SHALL open in place as a match does (SRH-016),
beside the conversation on a wide screen and over it on a phone, with the conversation kept as it was; closing it
SHALL show the conversation again.

#### Scenario: CHT-018.a Sources are links
- **GIVEN** a fake model whose answer names the id of a paper that `search.find` returned in that answer, and an id it never saw
- **WHEN** the answer is shown in Find
- **THEN** only the paper SHALL be listed under the answer, with its place `papers`

#### Scenario: CHT-018.b A source opens beside the chat
- **GIVEN** an answer in Find that names the paper `Eneco, bill for November`
- **WHEN** the user opens that source on a wide screen
- **THEN** the paper SHALL open in place with a link that opens it in Papers, the address SHALL still be Find's,
  and the answer SHALL still be shown beside it

### Requirement: CHT-019 Asked before
Find SHALL list the user's own chats from Find under Recent chats, newest first: the 5 most recent, each opening
its conversation again, and Show all when there are more, which lists every one in the same place. Another user's
chats SHALL NOT be listed (SRH-010).

#### Scenario: CHT-019.a Only my own
- **GIVEN** `alex` asked two questions from Find and `sam` asked one
- **WHEN** `alex` opens Find with nothing typed
- **THEN** it SHALL list `alex`'s two questions, newest first, and not `sam`'s

#### Scenario: CHT-019.b Show all
- **GIVEN** `alex` asked 7 questions from Find
- **WHEN** `alex` opens Find with nothing typed, and then asks for all of them
- **THEN** it SHALL first list the 5 newest with 2 more to show, and then all 7, newest first

### Requirement: CHT-020 Saying it does not know
The instructions of `chat.respond` SHALL tell the model to say plainly when what it can see does not answer the question, rather than guess. Its eval set SHALL hold at least 3 cases whose answer is not in the instance, each scored as passed only when the reply says it does not know.

#### Scenario: CHT-020.a Not known
- **WHEN** the eval set of `chat.respond` is loaded
- **THEN** it SHALL hold at least 3 cases whose expected reply says that the answer is not known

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
runs, folded behind "Show what I was thinking". Thinking text SHALL NOT be stored with the conversation.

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

### Requirement: CHT-026 Only tools that exist
The answer's schema in each `chat.respond` request SHALL allow only the names of the tools the request offers. A
call to any other tool SHALL have no effect, SHALL be returned to the model as an error that names the offered
tools, and SHALL NOT be shown or kept as a step.

#### Scenario: CHT-026.a Only the offered tools can be named
- **GIVEN** `example.tag` at `off` in `Household` and `example.search` registered as a read tool
- **WHEN** a message is sent in a `Household` conversation
- **THEN** the answer's schema in the request SHALL allow exactly the names of the offered tools, `example.search` among them and `example.tag` not

#### Scenario: CHT-026.b An invented tool
- **GIVEN** a fake model that ignores the schema and calls `mail.search`, which does not exist, then calls `example.search`, and then replies `Found 2 items`
- **WHEN** a user asks a question
- **THEN** the second request SHALL carry an error that names `example.search` as a tool it can use, the reply SHALL be `Found 2 items`, and the only step shown and kept SHALL be that of `example.search`
