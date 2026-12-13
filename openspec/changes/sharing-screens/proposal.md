# Who makes the changes, in Connections

Part of #251 (third of three changes). The owner approved the plan and the prototype in the session (recorded on #251):
build the sharing screens rather than drop the logic.

## Why
The write lease, handover, takeover, forks and replacing the data (SHR-002 to SHR-011) work in the backend, but
since the redesign no screen offers them: a reader can't ask to make changes, a holder can't hand over, a fork can't
be resolved, and data from another vault can't be picked.

## What changes
- Connections, Papers and backups: a row that says who makes the changes, shown once another computer uses the same
  data, with one action at a time: `Ask to take over` (then `Withdraw`), `Hand over`, `Take over` (asking first),
  `Choose one` for two versions, and `Delete the other version` once one is chosen.
- A service's `Change` sheet: `Use other data from <service>`, which lists the other autodo data in that account,
  unlocks one with a login name and password, says which changes here are in no copy yet, and replaces the data.
- The API gains these actions under `/api/office/sharing`, which a read-only computer may post (SHR-004).

## Constitution check
- P2: nothing new leaves the instance; the vault password is used in memory only, as in SHR-001.
- P3, P7: replacing needs an explicit acknowledgement of unsaved changes; deleting a set-aside copy is asked for;
  every action is audited, as before.
- P13: one writer at a time stays enforced by the lease; the screens only call it.
- No new outbound host or LLM egress.

## Scenario IDs
- Modified: SHR-004 (text), SHR-004.a, SHR-004.b
- Added: SHR-012.a, SHR-012.b, SHR-012.c, SHR-013.a, SHR-013.b, SHR-014.a, SHR-014.b
