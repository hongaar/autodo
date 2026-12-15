# constitution: Tailscale inside the container publishes the public calendar feed (P1), follow-up to #356 (#383)

## Why
The public feed of CAL-005 still needs two manual steps on the computer that runs autodo: publish port `8445`,
and run `tailscale funnel` once. The household server is a NAS that runs autodo in Container Manager, not through
the launcher, so the launcher can't take those steps. The owner chose on 2026-12-15 that autodo should do this
itself, from inside the container.

## What changes
- **Tailscale in the image.** The image ships the official static `tailscale` and `tailscaled` binaries, pinned
  by version and checksum. Spike #382 checks whether they can be fetched on demand instead.
- **The key when it is needed.** The first time a user turns on "Also for Proton or Google Calendar" and no
  Tailscale auth key is stored, the switch asks for one. The key is a write-only credential in the vault
  (CON-003). It shows in Connections as "Tailscale (calendar feed)", where it can be changed or removed.
- **Funnel follows the switch.** While any user has the public feed on and a key is stored, autodo runs
  `tailscaled` in userspace networking mode as the tailnet device `autodo`, with its state in `/state/tailscale`.
  It turns on Funnel on public port 443, forwarding to the feed-only listener on the container's loopback. When
  the last user turns the switch off, autodo turns Funnel off and stops `tailscaled`. Users run no command and
  publish no port. The listener binds `127.0.0.1` only.
- **The public URL** comes from Tailscale: `https://autodo.<tailnet>.ts.net/feed/<token>.ics`.
- **Health.** A check `calendar-feed` warns when a public feed is on but Funnel is not up: no key, an expired
  key, Funnel not allowed in the tailnet's policy, or no connection to Tailscale.
- **Docs, not a runbook.** The one-time steps in the Tailscale admin console (a tagged auth key, and Funnel
  allowed for that tag) go in a user article, `https://autodo.now/docs/calendar-feed`, on the docs site of #385.
  The key step and the health check link straight to it. `docs/runbooks/calendar-feed.md` goes. The
  `tailscale funnel` command and the `-p 8445` publish are gone.
- **Constitution P1** (version 1.13) gains one sentence after the calendar-feed exception, word for word:
  > To publish it, autodo may run Tailscale's own program while a public feed is on. That program reaches
  > Tailscale's coordination server and relays through autodo's host-checking proxy, and may also send UDP to
  > those relays, which that proxy can't check.

## Constitution check
- P1: changed as above. `tailscaled` reaches TCP hosts only through autodo's `CONNECT` proxy (`egress.py`),
  which allows only `controlplane.tailscale.com`, `login.tailscale.com` and `*.tailscale.com` relays. Peer
  connections are forced to go through relays (DERP only), and logs to Tailscale are turned off. Only the UDP
  probes to the relays are left unchecked. The program runs only while a public feed is on.
- P2/P5: the key never leaves the vault, except when it is handed to `tailscaled` at start. What leaves the home
  is what CAL-005 already sends: the feed.
- P14: configured in the UI. The switch asks for the key, and nothing is set up on the host.
- P16: storing and removing the key, and Funnel going up or down, are audited.
