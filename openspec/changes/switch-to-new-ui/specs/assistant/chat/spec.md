## RENAMED Requirements
- FROM: `### Requirement: CHT-001 A chat panel on every page`
- TO: `### Requirement: CHT-001 Conversations are kept`

## ADDED Requirements

### Requirement: CHT-021 Answers outlive the screen
An answer SHALL run on the server independently of the request that asked for it: leaving or reloading the app
SHALL NOT stop it, and asking for the conversation again SHALL give its reply once it is there. At most one
answer SHALL run per conversation.

#### Scenario: CHT-021.a Leaving mid-answer
- **GIVEN** a fake model that calls `example.search` and then replies `Found 2 items`
- **WHEN** a user asks a question from Find and the app asks for the answer again only after the reply was made
- **THEN** the answer SHALL hold `Found 2 items`, and the model SHALL have been called twice in total

## MODIFIED Requirements

### Requirement: CHT-002 The chat.respond workload
The `chat.respond` workload (profile `identifiers_and_entities`, with tools; its policy comes from the defaults, LLM-016) SHALL answer chat messages. Its request SHALL carry the scope's effective context, the newest messages that fit its context size, and the read tools and acting tools not `off` in the scope, each with name, description and input schema. Its answer SHALL be a reply, a list of tool calls and a confidence.

#### Scenario: CHT-002.a The workload is declared
- **WHEN** the workloads are listed
- **THEN** they SHALL include `chat.respond` as using tools, with the mode of the defaults

#### Scenario: CHT-002.b Tools that are off are not offered
- **GIVEN** `example.tag` at `off` in `Household` and `example.search` registered as a read tool
- **WHEN** a message is sent in a `Household` conversation
- **THEN** the request SHALL offer `example.search` and SHALL NOT offer `example.tag`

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

### Requirement: CHT-017 Asking from Find
A question asked from Find SHALL start a conversation (CHT-001) in the area in view, or with all areas in view in the default area, with the question as its first message, answered by `chat.respond` with the tools of CHT-003. The read tools SHALL search every area the user can see. The answer SHALL be shown as prose (CHT-015) with safe Markdown: paragraphs, lists, bold, inline code and links within the app; other markup, HTML included, SHALL show as text.

#### Scenario: CHT-017.a A question answered
- **GIVEN** a fake model for `chat.respond` that calls `search.find` for `eneco` and replies `You spent € 1.612,40 on energy so far this year.`
- **WHEN** `alex` asks `How much did I spend on energy this year?` from Find with all areas in view
- **THEN** a conversation of `alex` SHALL hold the question and the reply, in the default area `Household`, and Find SHALL show the reply

### Requirement: CHT-007 Feedback on replies
A vote on a reply SHALL be recorded as agreement or disagreement against the model that produced it (MSC-006). A later vote SHALL replace an earlier one.

#### Scenario: CHT-007.a A thumbs down
- **GIVEN** a reply answered by a local model
- **WHEN** a user votes against it
- **THEN** the outcomes of MSC-006 SHALL count one disagreement for that model on `chat.respond`

## REMOVED Requirements

### Requirement: CHT-010 Answers outlive the page
**Reason**: The old server-rendered UI is removed (ADR 0018). Stopping an answer has no place in Find.

**Migration**: CHT-021 keeps answers running on the server.

### Requirement: CHT-004 Streaming over SSE
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Find asks and then reads the answer (CHT-017, CHT-021); there is no stream.

### Requirement: CHT-005 Onboarding in chat
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Not replaced: an area is described in Settings (CFG-016 to CFG-018). The onboarding interview is a Backlog issue.

### Requirement: CHT-008 The chat side panel
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Find or ask (SRH-017, CHT-017).

### Requirement: CHT-009 Conversations open in the panel
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Asked before (CHT-019).

### Requirement: CHT-011 Progress and what was used
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Where I got this (CHT-018).

### Requirement: CHT-012 A model per conversation
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: The router chooses the model within the policy of `chat.respond` (LLM-003).

### Requirement: CHT-013 The scope of a chat
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: A question belongs to the area in view (CHT-017).

### Requirement: CHT-014 The message box and replies
**Reason**: The old server-rendered UI is removed (ADR 0018).

**Migration**: Find's field (SRH-017) and the prose of CHT-017.

