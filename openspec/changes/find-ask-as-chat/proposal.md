## Why
Asking in Find or ask is a single blind wait: the question goes out, a line blinks, and the answer appears or
doesn't. The owner wants ask mode to feel like a chat (#256): see what autodo is doing while it works, see the
model's thinking when it has some, stop an answer that goes the wrong way, and ask on about the same thing. The
first-use onboarding interview that the old chat panel hosted has no place in the app and goes.

## What changes
- **Live steps.** While an answer runs, Find shows each step as it happens: names hidden, each search or read
  with what it found, and "Thinking" while the model works. After the reply, the steps fold into "How I found
  this", kept with the reply.
- **The model's thinking.** When the chosen model returns thinking text, the gateway passes it on (names put back
  as in replies) and Find shows it under the steps, folded. It is not stored.
- **Stop.** A Stop button while an answer runs. The answer ends before its next model request or tool call, keeps
  its steps, and says it was stopped; the question can be asked again.
- **Follow-ups.** A box under the answer asks on in the same conversation; the model sees the earlier turns.
- **Answers outlive the screen**, now also while they run: asking returns at once, Find follows the answer live,
  and coming back mid-answer shows the steps so far and goes on.
- **Dropped:** the onboarding interview (no requirement left; code only).

Scenario IDs:
- ADDED: CHT-022.a, CHT-022.b, CHT-022.c, CHT-023.a, CHT-023.b, CHT-024.a, CHT-024.b, CHT-024.c, CHT-025.a,
  CHT-025.b, LLM-022.a, LLM-022.b, LLM-022.c
- MODIFIED: CHT-021 (adds CHT-021.b; CHT-021.a unchanged)
- REMOVED: none

## Constitution check
- **P5 AI on your terms:** no new egress, no new host. Thinking text comes back from the model already called;
  for an online model it is restored like the reply (RED-002), so no new data leaves the machine.
- **P2 privacy:** thinking text is shown live and never stored, logged or sent anywhere.
- **P7 accountable autonomy:** stopping only ends the answer; tool calls already made stay in the action log.
- No other principle is touched, and none is violated.

No new outbound host or LLM egress.
