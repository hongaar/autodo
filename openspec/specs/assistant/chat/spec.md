# assistant/chat Specification

## Purpose

A chat panel on every page, scoped to the current scope (design §5.7): the assistant answers with the scope's
context, uses read tools freely and acting tools within autonomy, streams its progress over SSE, hosts the
onboarding interview and asks the user questions when it notices a gap.

## Requirements

### Requirement: CHT-001 Conversations are kept
Each question asked (CHT-017) SHALL start a conversation, an item in its area (SCP-006) kept with its messages.
A conversation SHALL be found again only by its user (SRH-010) and listed under Asked before (CHT-019).

#### Scenario: CHT-001.a The panel follows the page's scope
- **GIVEN** the areas `Household` and `Example BV`
- **WHEN** a user asks a question from Find with `Example BV` in view
- **THEN** the conversation SHALL belong to `Example BV`, and the model request SHALL carry the effective
  context of `Example BV`

#### Scenario: CHT-001.b Conversations are kept
- **GIVEN** a question asked in Find in `Household` and its answer
- **WHEN** the user opens it again from Asked before
- **THEN** the question and the answer SHALL be shown

### Requirement: CHT-002 The chat.respond workload
The `chat.respond` workload (profile `identifiers_and_entities`, with tools; its policy comes from the defaults, LLM-016) SHALL answer chat messages. Its request SHALL carry the scope's effective context, the newest messages that fit its context size, and the read tools and acting tools not `off` in the scope, each with name, description and input schema. Its answer SHALL be a reply, a list of tool calls and a confidence.

#### Scenario: CHT-002.a The workload is declared
- **WHEN** the workloads are listed
- **THEN** they SHALL include `chat.respond` as using tools, with the mode of the defaults

#### Scenario: CHT-002.b Tools that are off are not offered
- **GIVEN** `example.tag` at `off` in `Household` and `example.search` registered as a read tool
- **WHEN** a message is sent in a `Household` conversation
- **THEN** the request SHALL offer `example.search` and SHALL NOT offer `example.tag`

### Requirement: CHT-003 Tools in chat
Tool calls in an answer SHALL run in order. Read tool results SHALL go back to the model in a next request, at most 4 requests per user message; at the limit, the last reply SHALL end with a note that the assistant stopped. Acting tool calls SHALL go through autonomy (AUT-004, AUT-005) with the reply as reason, and the conversation SHALL keep what became of each with a link to its action. An unknown tool or invalid input SHALL be returned to the model as an error, with no effect.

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

### Requirement: CHT-007 Feedback on replies
A vote on a reply SHALL be recorded as agreement or disagreement against the model that produced it (MSC-006). A later vote SHALL replace an earlier one.

#### Scenario: CHT-007.a A thumbs down
- **GIVEN** a reply answered by a local model
- **WHEN** a user votes against it
- **THEN** the outcomes of MSC-006 SHALL count one disagreement for that model on `chat.respond`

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
A `chat.respond` answer SHALL be able to name the items it used, by id. Find SHALL show them under the answer as links to their place, leaving out any id that was not in the answer's context or a tool result of that answer. When an answer names no item, Find SHALL show none and SHALL NOT invent any.

#### Scenario: CHT-018.a Sources are links
- **GIVEN** a fake model whose answer names the id of a paper that `search.find` returned in that answer, and an id it never saw
- **WHEN** the answer is shown in Find
- **THEN** only the paper SHALL be listed under the answer, linking to it in Papers

### Requirement: CHT-019 Asked before
Find SHALL list the questions the user asked from Find, newest first, at most 10, each opening its answer again. Another user's questions SHALL NOT be listed (SRH-010).

#### Scenario: CHT-019.a Only my own
- **GIVEN** `alex` asked two questions from Find and `sam` asked one
- **WHEN** `alex` opens Find with nothing typed
- **THEN** it SHALL list `alex`'s two questions, newest first, and not `sam`'s

### Requirement: CHT-020 Saying it does not know
The instructions of `chat.respond` SHALL tell the model to say plainly when what it can see does not answer the question, rather than guess. Its eval set SHALL hold at least 3 cases whose answer is not in the instance, each scored as passed only when the reply says it does not know.

#### Scenario: CHT-020.a Not known
- **WHEN** the eval set of `chat.respond` is loaded
- **THEN** it SHALL hold at least 3 cases whose expected reply says that the answer is not known

### Requirement: CHT-021 Answers outlive the screen
An answer SHALL run on the server independently of the request that asked for it: leaving or reloading the app
SHALL NOT stop it, and asking for the conversation again SHALL give its reply once it is there. At most one
answer SHALL run per conversation.

#### Scenario: CHT-021.a Leaving mid-answer
- **GIVEN** a fake model that calls `search.find` and then replies `Found 2 items`
- **WHEN** a user asks a question from Find and the app asks for the answer again only after the reply was made
- **THEN** the answer SHALL hold `Found 2 items`, and the model SHALL have been called twice in total
