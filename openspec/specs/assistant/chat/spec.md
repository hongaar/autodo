# assistant/chat Specification

## Purpose

A chat panel on every page, scoped to the current scope (design §5.7): the assistant answers with the scope's
context, uses read tools freely and acting tools within autonomy, streams its progress over SSE, hosts the
onboarding interview and asks the user questions when it notices a gap.

## Requirements

### Requirement: CHT-001 A chat panel on every page
Every page after login SHALL offer a chat panel, shown as a side panel (CHT-008). It SHALL be scoped to the scope of the page, else to the scope the user chose last, else to the default area (SCP-011). Each conversation SHALL be an item in its scope (SCP-006), kept with its messages, and listed on a conversations page from which it can be continued.

#### Scenario: CHT-001.a The panel follows the page's scope
- **GIVEN** the scopes `Household` and `Example BV`
- **WHEN** a user opens the chat panel on the page of `Example BV` and sends a message
- **THEN** the conversation SHALL belong to `Example BV`, and the model request SHALL carry the effective context of `Example BV`

#### Scenario: CHT-001.b Conversations are kept
- **GIVEN** a conversation of two messages in `Household`
- **WHEN** a user opens the conversations page and continues it
- **THEN** the earlier messages SHALL be shown, and the next request SHALL include them

### Requirement: CHT-002 The chat.respond workload
The `chat.respond` workload (profile `identifiers_and_entities`, with tools; its policy comes from the defaults, LLM-016) SHALL answer chat messages. Its request SHALL carry the scope's effective context, the newest messages that fit its context size, and the read tools and acting tools not `off` in the scope, each with name, description and input schema. Its answer SHALL be a reply, a list of tool calls and a confidence.

#### Scenario: CHT-002.a The workload is declared
- **WHEN** a user opens the workloads page
- **THEN** it SHALL list `chat.respond` as using tools, with the mode of the defaults

#### Scenario: CHT-002.b Tools that are off are not offered
- **GIVEN** `example.tag` at `off` in `Household` and `example.search` registered as a read tool
- **WHEN** a message is sent in a `Household` conversation
- **THEN** the request SHALL offer `example.search` and SHALL NOT offer `example.tag`

### Requirement: CHT-003 Tools in chat
Tool calls in an answer SHALL run in order. Read tool results SHALL go back to the model in a next request, at most 4 requests per user message; at the limit, the last reply SHALL be shown with a note that the assistant stopped. Acting tool calls SHALL go through autonomy (AUT-004, AUT-005) with the reply as reason, and the tool's step in the panel SHALL say what became of each and link to its action. An unknown tool or invalid input SHALL be returned to the model as an error, with no effect.

#### Scenario: CHT-003.a A read tool's result goes back to the model
- **GIVEN** a fake model that first calls `example.search` and then replies `Found 2 items`
- **WHEN** a user sends a message
- **THEN** the second request SHALL contain the tool's result, and the panel SHALL show `Found 2 items`

#### Scenario: CHT-003.b Acting tools follow autonomy
- **GIVEN** `example.tag` at `suggest` in `Household`, and a fake model that calls it and replies `I proposed a tag`
- **WHEN** a user sends a message in a `Household` conversation
- **THEN** a proposal SHALL be recorded with the reply as its reason, nothing SHALL be applied, the tool's step SHALL say `proposed` and link to the proposal, and the reply text SHALL be `I proposed a tag`

#### Scenario: CHT-003.c The request limit
- **GIVEN** a fake model that calls `example.search` in every answer
- **WHEN** a user sends a message
- **THEN** the model SHALL be called 4 times, and the panel SHALL show the last reply with the note that the assistant stopped

### Requirement: CHT-004 Streaming over SSE
The panel SHALL receive an answer as a server-sent event stream: a `model` event per model tried, a `tool` event per tool call as it runs, the reply, then `end`. Events SHALL carry increasing ids, and a stream reopened with the last id seen SHALL continue after it. When the call waits (LLM-006, LLM-007), the stream SHALL send the reason, keep the message and offer to send it again. The stream SHALL require a session (USR-005) and load nothing from elsewhere (WEB-003).

#### Scenario: CHT-004.a Events in order
- **GIVEN** the fake model from CHT-003.a
- **WHEN** a user sends a message and reads the stream
- **THEN** the stream SHALL carry a `model` event, a `tool` event for `example.search`, a second `model` event, then a `reply` event with `Found 2 items`, then an `end` event

#### Scenario: CHT-004.b A waiting answer
- **GIVEN** no reachable model that the policy of `chat.respond` allows
- **WHEN** a user sends a message
- **THEN** the stream SHALL carry a `waiting` event with the reason, and the conversation SHALL keep the message and offer to send it again

#### Scenario: CHT-004.c The panel in a browser
- **GIVEN** the fake model from CHT-003.a
- **WHEN** a user types a message in the panel on the scope page in a browser
- **THEN** the panel SHALL show the tool step and then `Found 2 items` without a page reload

### Requirement: CHT-005 Onboarding in chat
A scope's page SHALL offer to run the onboarding interview (SCP-008) in chat. The assistant SHALL ask its questions one at a time, then draft a charter with `scope.draft_charter` and offer it through the `internal` tool `scope.set_charter` (default level `suggest`), whose inverse restores the previous charter version.

#### Scenario: CHT-005.a The interview in chat ends in a charter proposal
- **GIVEN** a new scope `Example BV` and a fake model that drafts a charter
- **WHEN** a user starts the interview in chat and answers each question
- **THEN** the panel SHALL have asked the four questions one at a time, a `scope.set_charter` proposal with the draft SHALL wait in the queue, and the charter SHALL stay empty until it is approved

### Requirement: CHT-006 Questions from the assistant
Workloads and tools SHALL be able to raise a question in a scope, with a text and optionally the item it is about. Open questions SHALL be listed on the briefing (BRF-005). Answering one SHALL open a conversation in its scope that starts with the question and the item, and close the question. A user SHALL be able to dismiss a question, which SHALL be recorded as an episode `ignored`.

#### Scenario: CHT-006.a Answering a question
- **GIVEN** the open question `Is Example Supplies a supplier of Example BV?` in `Example BV`
- **WHEN** `alex` answers it from the briefing with `Yes`
- **THEN** a conversation in `Example BV` SHALL start with the question and the answer, and the question SHALL no longer be open

#### Scenario: CHT-006.b Dismissing a question
- **WHEN** `alex` dismisses an open question
- **THEN** it SHALL no longer be open, and its scope SHALL get an episode `ignored` naming it

### Requirement: CHT-007 Feedback on replies
Each reply SHALL offer thumbs up and thumbs down, recorded as agreement or disagreement against the model that produced it (MSC-006). A user SHALL be able to change their vote, and the last vote SHALL count.

#### Scenario: CHT-007.a A thumbs down
- **GIVEN** a reply answered by a local model
- **WHEN** a user gives it thumbs down
- **THEN** the scoreboard SHALL count one disagreement for that model on `chat.respond`

### Requirement: CHT-008 The chat side panel
A Chat button in the top bar, and `Ctrl+.` (`⌘.` on a Mac), SHALL open the chat panel on the right: beside the page from 1280px wide, covering it when narrower, full screen below 640px. Escape SHALL close it and return focus to the Chat button. Between pages it SHALL stay open or closed, on the same conversation; the conversations page SHALL NOT show it, and it SHALL continue with the conversation open there. Without JavaScript the Chat button SHALL lead to a page where a message can be sent.

#### Scenario: CHT-008.a It stays open across pages
- **GIVEN** a conversation of two messages in `Household`, open on the conversations page in a browser
- **WHEN** the user goes to the scopes page, opens the panel, then follows the sidebar link to the home page
- **THEN** the panel SHALL show the same two messages, and still be open on the home page

#### Scenario: CHT-008.b Keyboard
- **WHEN** a user presses `Ctrl+.` on the home page in a browser, then Escape
- **THEN** the panel SHALL open with focus in the message box, then close with focus on the Chat button

#### Scenario: CHT-008.c Wide and narrow screens
- **WHEN** the panel is opened in a browser 1440px wide, and again in one 800px wide
- **THEN** at 1440px no part of the page's main content SHALL be covered by the panel, and at 800px the panel SHALL cover the page

#### Scenario: CHT-008.d Without JavaScript
- **WHEN** a client without JavaScript follows the Chat button
- **THEN** it SHALL get a page with a scope choice and a message field that sends a message

### Requirement: CHT-009 Conversations open in the panel
Links to a conversation (the briefing, after answering a question) SHALL open it in the panel, or without JavaScript or in a new tab on the conversations page. That page SHALL list the user's conversations, with search and New chat, beside the open one, opening a chosen one without a reload at `/conversations/{id}`. The panel's header SHALL show the title, a history (newest first, by Today and Earlier, with scopes, searchable by title), New chat, and a link to the conversations page.

#### Scenario: CHT-009.a Opening from the conversations page
- **GIVEN** a conversation `Insurance renewal` of two messages in `Household`
- **WHEN** a user clicks it in the list on the conversations page in a browser
- **THEN** its two messages SHALL show beside the list, the address SHALL be `/conversations/{id}`, and the page SHALL NOT reload

#### Scenario: CHT-009.b History and search
- **GIVEN** the user's conversations `Insurance renewal` in `Household` from today and `School trip costs` in `Household` from last week, and another user's conversation `Example quote`
- **WHEN** the user opens the history and then searches for `trip`
- **THEN** the history SHALL show `Insurance renewal` under Today and `School trip costs` under Earlier, each with `Household`, SHALL NOT show `Example quote`, and after the search SHALL show only `School trip costs`

#### Scenario: CHT-009.c New chat
- **GIVEN** a conversation open in the panel on the page of `Example BV`
- **WHEN** the user chooses New chat and sends `Hello`
- **THEN** a new conversation in `Example BV` SHALL start with `Hello`, and the earlier conversation SHALL be unchanged

### Requirement: CHT-010 Answers outlive the page
An answer SHALL run on the server independently of the stream that shows it: leaving or reloading the page SHALL NOT stop it, and the panel on the next page SHALL pick up its progress. At most one answer SHALL run per conversation. While an answer runs, the panel SHALL offer Stop, which SHALL end the answer before its next model request or tool call, keep what was done, and end the reply with the note `Stopped by you.`

#### Scenario: CHT-010.a Leaving mid-answer
- **GIVEN** a fake model that calls `example.search` and then, after the stream is closed, replies `Found 2 items`
- **WHEN** a user sends a message, closes the stream after the `tool` event, and opens the stream again with the last event id
- **THEN** the second stream SHALL carry the `reply` event with `Found 2 items` and the `end` event and SHALL NOT repeat the `tool` event, and the model SHALL have been called twice in total

#### Scenario: CHT-010.b Stop
- **GIVEN** the fake model from CHT-003.c
- **WHEN** a user sends a message and chooses Stop after the first `tool` event
- **THEN** the model SHALL have been called once or twice, not 4 times, and the reply SHALL end with `Stopped by you.`

### Requirement: CHT-011 Progress and what was used
While an answer runs, the panel SHALL show which model works, by name and as local or cloud, when names are hidden on a local model first, and when the work moves to a larger model. Each tool step SHALL have a one-line result: items found, what became of an acting tool with a link, or the error; tool results SHALL NOT reach the browser. After the reply the steps SHALL fold into one line. Each reply SHALL show the model that answered it, as local or cloud.

#### Scenario: CHT-011.a Which model is working
- **GIVEN** a `local_first` policy for `chat.respond`, a local model `local-test` answering with confidence `0.3` and a cloud model `cloud-small` answering with `0.9`
- **WHEN** a user sends a message
- **THEN** the stream SHALL carry a `model` event for `local-test` as local, then one for `cloud-small` as cloud marked as moving to a larger model, and the reply SHALL name `cloud-small` as cloud

#### Scenario: CHT-011.b Tool summaries
- **GIVEN** a fake model that calls `example.search`, which returns 2 items, and `example.tag` at `suggest`
- **WHEN** a user sends a message
- **THEN** the `tool` events SHALL carry the summaries `2 found` and `proposed` with the action's link, and SHALL NOT carry the search's result

#### Scenario: CHT-011.c Folded steps in a browser
- **GIVEN** the fake model from CHT-011.b
- **WHEN** the reply is shown in the panel in a browser
- **THEN** the panel SHALL show `Used 2 tools` with the steps hidden, opening it SHALL show both steps, and the reply SHALL show the answering model's name

#### Scenario: CHT-011.d The chat shows that names are being hidden
- **GIVEN** `cloud_only` for `chat.respond`, *Hide names first* on in the defaults, a local model `local-test` and a cloud model `cloud-small`
- **WHEN** a user sends a message
- **THEN** the stream SHALL carry a `redacting` event naming `local-test` before the `model` event for `cloud-small`, and the panel SHALL show `Hiding names on this computer (local-test)…` until that `model` event

### Requirement: CHT-012 A model per conversation
Each conversation SHALL offer a model choice: Auto, where the router chooses within the policy of `chat.respond`, or one model of those the policy's mode allows on this instance, grouped as local and cloud; no other model SHALL be offered. A chosen model SHALL answer later messages without moving to another (LLM-013); if it cannot, the message SHALL wait and the panel SHALL offer to switch to Auto. A change of choice SHALL be in the audit log.

#### Scenario: CHT-012.a Only allowed models are offered
- **GIVEN** the local model `local-test` and the cloud model `cloud-small`, and the policy `local_only` for `chat.respond`
- **WHEN** a user opens the model choice of a conversation
- **THEN** it SHALL offer Auto and `local-test`, and SHALL NOT offer `cloud-small`

#### Scenario: CHT-012.b A chosen model answers
- **GIVEN** the policy `local_first`, a local model `local-test` answering with confidence `0.3` and a cloud model `cloud-small`, and a conversation set to `local-test`
- **WHEN** a user sends a message
- **THEN** `local-test` SHALL answer, `cloud-small` SHALL receive nothing, and the audit log SHALL record the choice of `local-test`

#### Scenario: CHT-012.c The chosen model is unreachable
- **GIVEN** a conversation set to `local-test`, which refuses connections, and a reachable `cloud-small`
- **WHEN** a user sends a message and then chooses to switch to Auto
- **THEN** the message SHALL first wait with an offer to switch to Auto, and after the switch `cloud-small` SHALL answer it

### Requirement: CHT-013 The scope of a chat
The message box SHALL show the conversation's scope as a small control, not a labelled field. For a new chat it SHALL start at the scope CHT-001 picks and let the user choose another scope. Once a conversation has a message its scope SHALL be fixed; choosing another scope from the control SHALL start a new chat in that scope.

#### Scenario: CHT-013.a Choosing the scope of a new chat
- **GIVEN** the scopes `Household` and `Example BV`, and the panel opened on the page of `Household` in a browser
- **WHEN** the user picks `Example BV` in the scope control and sends `Hello`
- **THEN** the new conversation SHALL belong to `Example BV`

#### Scenario: CHT-013.b A started conversation keeps its scope
- **GIVEN** a conversation in `Household`, open in the panel in a browser
- **WHEN** the user picks `Example BV` in the scope control and sends `Hello`
- **THEN** a new conversation in `Example BV` SHALL start with `Hello`, and the conversation in `Household` SHALL be unchanged

### Requirement: CHT-014 The message box and replies
Enter SHALL send and Shift+Enter SHALL start a new line; the box SHALL grow up to 8 lines. Replies SHALL render a safe Markdown subset: paragraphs, lists, bold, inline code, and links to pages of this instance; other markup, HTML included, SHALL show as text. A new chat SHALL suggest messages for its scope, including the onboarding interview (CHT-005) when the scope has no charter. A waiting message SHALL offer Send again in the panel.

#### Scenario: CHT-014.a Enter and Shift+Enter
- **WHEN** a user types `line one`, presses Shift+Enter, types `line two` and presses Enter in the panel in a browser
- **THEN** one message SHALL be sent with the text `line one` and `line two` on two lines

#### Scenario: CHT-014.b Safe Markdown
- **GIVEN** a fake model that replies `**Due:** [the item](/items/1), [elsewhere](https://example.com) <script>x</script>`
- **WHEN** the reply is shown
- **THEN** `Due:` SHALL be bold, `the item` SHALL link to `/items/1`, `elsewhere` SHALL NOT be a link, and `<script>x</script>` SHALL be shown as text and not run

#### Scenario: CHT-014.c Suggestions
- **GIVEN** the scope `Example BV` without a charter
- **WHEN** a user opens a new chat in `Example BV`
- **THEN** the panel SHALL suggest messages including `Start the onboarding interview`, and choosing that SHALL start the interview in `Example BV`

#### Scenario: CHT-014.d Send again in the panel
- **GIVEN** no reachable model that the policy of `chat.respond` allows
- **WHEN** a user sends a message in the panel in a browser, a model becomes reachable, and the user chooses Send again
- **THEN** the panel SHALL show the reply without a page reload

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
A question asked from Find SHALL start a conversation (CHT-001) in the area in view, or with all areas in view in the default area, with the question as its first message, answered by `chat.respond` with the tools of CHT-003 and streamed as in CHT-004. The read tools SHALL search every area the user can see. The answer SHALL be shown as prose (CHT-014, CHT-015), without the steps of CHT-011 unless asked for.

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
