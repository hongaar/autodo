## Why

While the public calendar feed's Tailscale runs, autodo asks `tailscaled`'s local API `whois` about every
loopback client of the app and of its `CONNECT` egress proxies (CAL-014), and refuses a client when the answer
doesn't come within 2 seconds. For a client Tailscale did *not* forward, which is nearly every client, `tailscaled`
sleeps about 180 ms before it answers "no match" (a deliberate wait in its proxy map for tailscale/tailscale#1616),
and it does so while holding its backend's single lock. So these calls queue one after another: a page load of 30
requests needs about 5.4 seconds of `whois`, most calls time out, and the app's own Proton Drive client is refused
by the `proton_drive` proxy (#434). Even without a burst, every request to the app pays about 180 ms while the feed
is public. Measured on `tailscaled` v1.106.6, the version autodo ships: one call 0.18 s, two at once time out.

## What Changes

- autodo no longer asks Tailscale who a loopback client is. It checks the connection itself: in userspace
  networking mode `tailscaled` forwards a tailnet device by opening the loopback connection from its own process,
  so a client is forwarded exactly when `tailscaled` holds the other end of the connection. autodo finds that end
  in the kernel's socket table (`/proc/net/tcp`) and looks for it among the open files of the `tailscaled` it
  started. This is exact, takes about a millisecond, and doesn't queue.
- A client autodo cannot check (its end already gone, or the socket table unreadable) is refused, as an
  unanswered `whois` is now.
- **MODIFIED** CAL-014: the requirement says autodo checks who holds the connection instead of asking Tailscale.
  Scenarios CAL-014.a, .b and .c keep their meaning with the new wording; **ADDED** CAL-014.d: a burst of local
  requests is served and Tailscale is asked nothing.

## Capabilities

### Modified Capabilities

- `tasks/calendar-export`: CAL-014 (requirement text, scenarios a, b, c reworded; scenario d added).

## Impact

- Scenario IDs: CAL-014.a, CAL-014.b, CAL-014.c modified; CAL-014.d added.
- Constitution: P1 (never exposed: tailnet devices still can't reach the app or the proxies; the check is exact
  instead of best effort) and P2 (no data involved). It violates none.
- No new outbound host and no LLM egress. Nothing leaves the machine; autodo stops talking to `tailscaled`'s local
  API for this.
- Code: `backend/autodo/adapters/net/tailscale.py` (the lookup it registers), the fake `tailscaled` in
  `tests/fixtures/tailscale.py`, and the CAL-014 tests.
