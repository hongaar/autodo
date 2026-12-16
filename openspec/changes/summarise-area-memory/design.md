## Decisions

- **Core stays pure.** The share, the threshold and how a summary is fitted into a context live in
  `core/scopes/context.py` and `core/memory/summary.py` with no I/O. `ScopeService` loads, calls the gateway and
  stores. The workload goes through the LLM gateway port like every other one; no adapter is involved beyond the
  SQLite store.
- **Storage.** One table `memory_summaries` (scope id, text, source item ids as JSON, made at, call id), one row
  per area, replaced on each remake.
- **Current or stale.** A summary is current when each source item still exists in the area with an
  `updated_at` no later than the summary's `made_at`. Items added later are not covered and go in as originals.
- **When it's made.** The daily `memory-update` job, after its proposals, remakes a summary for each area whose
  eligible items (non-sensitive scope facts, rules for every workload) take more than 1,000 tokens and differ from
  the current summary's sources. An area under the threshold loses its summary. A waiting call retries next run.
- **Size.** At most 2,000 characters; a longer answer is cut at the last full sentence within the limit.
- **Data that leaves the machine.** Only through the gateway: the eligible items' texts, redacted as the gateway
  does for the chosen model.
