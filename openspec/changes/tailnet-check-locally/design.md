## Context

`TailscalePublisher` starts `tailscaled` as a child process in userspace networking mode. A tailnet device's
connection to the device's tailnet address on port N becomes a TCP connection that `tailscaled` itself dials to
`127.0.0.1:N`. While it runs, the publisher registers a lookup in `autodo.adapters.net.tailnet.CALLERS`; the app's
security middleware and every `ConnectProxy` ask it about each loopback client.

## Decisions

- **D1 Check the socket's owner, not `whois`.** For a loopback client `127.0.0.1:p`, read `/proc/net/tcp` (and
  `/proc/net/tcp6` for IPv4-mapped entries), find the established socket whose local address is `127.0.0.1:p`, and
  take its inode. The client is forwarded when `/proc/<tailscaled pid>/fd` holds `socket:[inode]`. Both files are
  readable by the same user in the same container; no privilege is added. Rejected: caching `whois` answers (a
  "no match" can't safely outlive its connection, and the first burst still queues), limiting or retrying `whois`
  calls (still 180 ms per request, serialised), a longer timeout (pages take seconds).
- **D2 Fail closed.** No matching socket, an inode of 0, or an unreadable `/proc` counts as forwarded, as an
  unanswered `whois` does today. A client whose end is already gone loses nothing.
- **D3 Ports and adapters.** The check stays in the Tailscale adapter; `tailnet.py` and its callers don't change.

## Risks

- A future `tailscaled` that forwards through a helper process would be missed. The fake `tailscaled` in the
  tests forwards from its own process like the real one, and the check is pinned to the image's version.
