## ADDED Requirements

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
