# proton-block-hosts

## Why
With `proton_drive` connected, every sync and the `storage` health check fail with a raw JavaScript stack trace
ending in "1 item(s) failed to download" (#152). The Proton Drive CLI downloads and uploads file contents from
regional block-storage hosts that Proton's API hands out per file. The driver declares none of them
(`BLOCK_HOSTS` is empty, ADR 0017 "until they are measured"), so autodo's CONNECT proxy refuses them. Logs from a
failing sync show `fra-storage.proton.me` and `zrh-storage.proton.me` (synthetic run, no user data involved).

## What changes
1. **Declare Proton's block-storage hosts.** The `proton_drive` driver also tunnels to exactly
   `fra-storage.proton.me` and `zrh-storage.proton.me`. Nothing else under `proton.me` is added, and the API host
   stays `drive-api.proton.me`. Another region Proton hands out later stays refused until it is added by a
   reviewed change; the readable error below names it (owner's answer Q90: exact list, see design D1).
2. **A refused host is readable.** When the CLI fails and the proxy refused an undeclared host during that call,
   the error says "Proton Drive needs a storage server autodo doesn't allow yet (<host>)". Otherwise the error
   shows only the CLI's last non-empty output line, never a stack trace. This text is what the sync job and the
   `storage` check (HLT-008.b) show.

## Constitution check
- **P1 (outbound only to declared hosts): touched.** This adds outbound hosts for an existing connection. They
  are declared by name by the adapter, live in Proton's own domain, carry only vault-encrypted blocks (the CLI encrypts
  them end-to-end as well), and every other host stays refused and logged. Not violated.
- P2: the observed host names are public infrastructure names, not personal data. Fixtures stay synthetic.
- P5 (secrets): unchanged; the error text is redacted as before and holds no session data.
- No money, no LLM egress, no new effects.

## New outbound hosts
**Yes:** `fra-storage.proton.me` and `zrh-storage.proton.me`, for the `proton_drive` driver only, through its
CONNECT proxy on port 443.

## Scenario IDs
| ID | Change |
|---|---|
| STO-013.d Proton block-storage hosts | Added |
| STO-013.e A refused host is named in the error | Added |
| STO-013 text, .a, .b, .c | Unchanged (carried in the MODIFIED block) |

## Docs
ADR 0017 (consequence on block hosts) and `docs/integrations.md` (Proton Drive hosts) are updated. Spike #9's
remaining item (block hosts) is settled by this change.
