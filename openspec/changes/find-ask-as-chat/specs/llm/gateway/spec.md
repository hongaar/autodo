## ADDED Requirements

### Requirement: LLM-022 Thinking passed on
When a model returns thinking text with its answer (the `reasoning_content` of an `openai_compatible` answer, the
thinking blocks of an `anthropic` answer), a caller following the call's progress (LLM-014) SHALL be told that
text. For a model not on this computer, placeholders in it SHALL be restored as in the answer (RED-002). Thinking
text SHALL NOT be stored or written to any log.

#### Scenario: LLM-022.a Thinking from an OpenAI-compatible server
- **GIVEN** an `openai_compatible` local test server that answers with `reasoning_content` `Look in Papers first.`
- **WHEN** a workload is called with a progress listener
- **THEN** the listener SHALL be told the thinking `Look in Papers first.`

#### Scenario: LLM-022.b Thinking from Anthropic
- **GIVEN** an `anthropic` local test server that answers with a thinking block `Look in Papers first.` before the text
- **WHEN** a workload is called with a progress listener
- **THEN** the listener SHALL be told the thinking `Look in Papers first.`, and the answer SHALL be the text alone

#### Scenario: LLM-022.c Names put back in thinking
- **GIVEN** a chosen online model that thinks with the placeholder it was sent for the name `Noor Jansen`
- **WHEN** a workload is called with a progress listener
- **THEN** the listener SHALL be told the thinking with `Noor Jansen` in place of the placeholder
