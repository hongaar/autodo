## Why
The first Today after a login waited for every health check, because there was no report yet to answer from. With
cloud storage connected those checks go over the network, and Today took about 20 seconds to show. HLT-014 already
said Today does not wait for the checks; it left out the moment right after unlocking, when no report exists.

## What changes
- The checks start in the background as soon as the vault unlocks, so a report is usually in by the first ask.
- Today never waits for them: with no report yet it answers without problem cards for the checks, and those come
  with the next answer once the checks are in.
- Logging, not behaviour: a request that takes a second or more is logged with its time, the health checks log how
  long each took, and the dev reload worker now logs autodo's own lines (masked, VLT-004.b) like the server does.

## Constitution check
No effect, privacy, money or egress change: the same checks run, only earlier and off the request. The log lines
hold a method, a path and times, no data. No stored data changes.

## Scenarios
MODIFIED: HLT-014 (requirement reworded), HLT-014.b. ADDED: HLT-014.c.
