# Design

## D1 Memory only, not an encrypted table
The database is what cloud storage copies (P8). A table would need an exception in that copy, a cleanup job, and
would still leave deleted text in free pages and older generations. A bounded list in the process needs none of it.
The price: a restart or an upgrade empties it, and the dev stack restarts on every backend change. Comparing a
prompt before and after a change is what `tools/llm_eval` with its synthetic cases is for.

Memory can reach the host's swap. The vault's data key already carries that risk (ADR 0006).

## D2 Where it sits
- `core/llm/recorder.py`: a bounded, thread-safe list with a start and end time. No port: it has no outside.
- `core/llm/gateway.py` hands it the request, the raw answer, the outcome and the call's placeholders once the call
  ends. While it is off, nothing is built or kept.
- The redactor remembers per placeholder what made it: a fixed rule, a known value or the name finder. A label alone
  does not say so, since a known value may carry any label.
- The composition root (`autodo/llm.py`) owns starting, stopping and who may see a call; the web adapter only shows.

## D3 What is not recorded
Checking a connection and making vectors: there is nothing to read in either, and an indexing run would push out
every call worth reading. A call that waited has no request, so there is nothing to record.

## D4 Limits
50 calls and 10 MB of text, the oldest dropped first. A single call larger than the limit is left out with its
measurements shown and a note, so the limit always holds.

## D5 Which chats
A call made for a chat carries its user. It is listed and served to that user only; for anyone else it does not
exist, also not as a count.

## D6 Data that leaves the machine
None. "Try the name hiding" runs the name finder in the container.
