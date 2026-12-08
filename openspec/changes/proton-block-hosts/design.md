# Design: proton-block-hosts

## Ports and adapters
Only `adapters/storage/proton_drive.py` and `adapters/net/egress.py` change. Core is untouched: it sees a
`StorageError` with a readable message, as before.

## D1 Exact list or a narrow pattern
Proton's API picks a block-storage host per file, by region. Two were observed (`fra-storage.proton.me`,
`zrh-storage.proton.me`); others are likely (Proton runs data centres in more places and may move blocks).

| Option | For | Against |
|---|---|---|
| **A. Exact list (`fra-…`, `zrh-…`) (chosen)** | Smallest declaration; every new host is a reviewed change | Sync breaks again, for some users only, whenever Proton hands out another region, until a release ships |
| B. Narrow pattern `<label>-storage.proton.me` (was recommended) | Survives new regions; still pinned to Proton's own domain and naming | Declares hosts nobody has seen yet |

**Decision: A** (owner's answer Q90, 2026-12-08). The recommendation was B; the record of it stays below.
The pattern is anchored at both ends: exactly one extra DNS label, lowercase letters and
digits only, followed by `-storage.proton.me`. `proton.me` is Proton's own domain, so every host the pattern
matches is run by the same provider the user already trusts with the data, and the data is encrypted by the
vault and by the CLI before it leaves. A host such as `fra-storage.proton.me.example.com`,
`a.fra-storage.proton.me` or `account.proton.me` is still refused and logged. With D2 a host outside the pattern
fails readably, so the pattern doesn't need to guess everything.

With A, `BLOCK_HOSTS` lists the two hosts, `Allowlist` stays exact-match, and D2's message is how users (and
the next change) find a missing region.

## D2 The readable error
`ConnectProxy` already records refused hosts. It gets a separate record of hosts refused **because they are
undeclared** (a 502 from an unreachable declared host is not that). After a failed CLI call:
- if any undeclared host was refused: `Proton Drive needs a storage server autodo doesn't allow yet (<hosts>)`,
  hosts deduplicated in order;
- otherwise: `the Proton Drive CLI failed: <last non-empty line of stderr, else stdout>`, redacted and cut to
  300 characters. The expired sign-in detection still looks at the whole output.

## Data leaving the machine
Unchanged in kind: vault-encrypted objects, through the `proton_drive` adapter, now able to reach Proton's
block-storage hosts as the CLI needs.
