# constitution: open autodo on the household's tailnet

## Why
A household server (a NAS, #264) is only useful away from home if the family's phones and laptops can reach it.
Today autodo serves its app to the machine and, opt-in, the home network only, and refuses tailnet devices on
purpose (CAL-014). The owner chose (2026-12-18) to let autodo's own built-in Tailscale open the app to the
household's tailnet, switched on in autodo's own screens, on any install. The UI stays off the public internet.

## What Changes
- **Constitution P1 (v1.15):** "LAN access is an opt-in setting" becomes "LAN access, and access from the
  household's own tailnet (a private network the household controls), are opt-in settings per instance". The
  UI stays off the public internet; Funnel stays for the calendar feed only.
- **A switch "Open on your tailnet"** (`computer.tailnet`, off by default) in Settings under This installation,
  next to "Open on the home network", and as the row "Open from anywhere" in the Tailscale group of Connections.
  It needs the Tailscale key. While on, Tailscale runs (also without a public feed) and serves the app to the
  tailnet only, at `https://autodo.<tailnet>.ts.net`, with Tailscale's publicly trusted certificate.
- **The public calendar feed moves to Funnel port 8443.** Feed links become
  `https://autodo.<tailnet>.ts.net:8443/feed/<token>.ics`; users paste them again once (owner: fine in this phase).
- **CAL-014 becomes conditional:** tailnet devices stay refused while the switch is off, and get the login page
  while it is on. The helper proxy keeps refusing them.
- **Passkeys** can be added on the tailnet name while the switch is on.
- **Connections:** one "Tailscale" group with the rows Open from anywhere, Calendar feed (Pause as today) and
  Tailscale key.
- **Health:** a `tailnet` check warns while the switch is on but the app is not served.
- **Docs:** "From anywhere" in the NAS guide and Getting started; the calendar-feed article names port 8443.

## Constitution
- Touches **P1** (text above). The app is still never on the public internet: serve on the tailnet is not Funnel,
  and every tailnet client still logs in. No new outbound host: Tailscale's coordination server, its relays and
  `acme-v02.api.letsencrypt.org` are already allowed for Tailscale (P1 v1.14). The tailnet certificate is
  Tailscale's own, fetched the same way as Funnel's.
- P2, P3, P5, P14 (all settings in the UI, Tailscale already in the image), P16: unaffected. No LLM egress.

## Scenarios
- Added: WEB-006.a, WEB-006.b, WEB-006.c, WEB-006.d, WEB-006.e, WEB-007.a, WEB-007.b, CAL-016.b
- Modified: CAL-009.a, CAL-010 (body), CAL-013 (body), CAL-014.a, CAL-014.c (body unchanged), CAL-016.a,
  USR-010 (body), SET-011 (body)
- Added in modified requirements: CAL-014.e, USR-010.h
- Removed: none

## Capabilities
- `platform/web-access`: WEB-006 Open on your tailnet, WEB-007 Health of the tailnet (new)
- `tasks/calendar-export`: CAL-009, CAL-010, CAL-013, CAL-014, CAL-016 (modified)
- `platform/users-and-audit`: USR-010 (modified)
- `platform/settings-store`: SET-011 (modified)

## Impact
- `backend/autodo/adapters/net/tailscale.py` (serve and Funnel per job), `calendar_feed.py`, the security
  middleware, settings, health, passkeys; Connections and Settings in the frontend; gallery; prototype;
  `docs/constitution.md`, `docs/server/plan.md`, `site/docs/{nas,getting-started,calendar-feed}.md`.
- Feed links change once (heads-up in the changelog).
