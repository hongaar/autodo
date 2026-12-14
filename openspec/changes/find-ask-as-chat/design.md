## Context
Find's ask is synchronous today: `POST /find/ask` runs `chat.respond` to the end. The chat service already emits
events (`hiding_names`, `model`, `tool`, `reply`, `waiting`, `end`), has a stop flag checked before each model
request and tool call, and a `ChatRunner` that runs answers on worker threads and lets a follower read events
from any point. None of that is reached by a route.

## Decisions
- **D1 Runner and events.** `POST /find/ask` and the new `POST /find/answers/{id}/ask` (a follow-up) start the
  answer on the instance's `ChatRunner` and return the conversation at once, state `running`.
  `GET /find/answers/{id}/events?after=n` is a server-sent event stream of the run's events from `n`, ending at
  `end`; a run that finished is replayed from its stored messages, so a follower never misses the reply.
  `POST /find/answers/{id}/stop` sets the stop flag. One answer per conversation (the runner refuses a second).
- **D2 Steps kept, thinking not.** Tool events are already stored with the reply (`tool_events`); the Answered
  contract carries them as `steps` per turn. A `thinking` event is emitted to followers only and kept in the
  run's in-memory event list until the run is forgotten, never in the database.
- **D3 Turns.** The Answered contract becomes a conversation: `turns`, each with the question, its state
  (`running`, `answered`, `stopped`, `waiting`), its steps, reply, sources and known. Asked before stays one row
  per conversation, by its first question.
- **D4 Thinking in the LLM port.** `ModelAnswer` gets `thinking: str`. The SDK adapter fills it from
  `reasoning_content` (OpenAI-compatible: LM Studio, Ollama, OpenAI) and from Anthropic thinking blocks. The gateway
  restores placeholders in it for an online model and tells the progress listener `thinking:<text>` (as a typed
  progress value, not a model name). Core stays free of provider code: only the adapter knows where thinking sits.
- **D5 Stop wording.** A stopped answer keeps its steps and reply text `Stopped.`; Find shows "Stopped." with
  Ask again, which asks the same question again in the same conversation.
- **D6 Dropped.** The onboarding interview (`onboarding` conversation mode, its questions, `scope.draft_charter`
  and the charter tool's interview flag) is deleted.

## Ports and adapters
LLM port (`ModelAnswer.thinking`) and the SDK adapter. Nothing new leaves the machine: thinking text comes back
from the call already made, and is restored and shown on this computer only.
