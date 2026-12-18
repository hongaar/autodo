# Design: open autodo on the household's tailnet

## One Tailscale, two jobs
The Tailscale autodo already runs for the public feed (CAL-009) gets a second job. It runs while either job
needs it and a key is stored. Its serve settings are rebuilt from scratch on every change (`serve reset`, then
what is on): `serve --bg --https=443 https+insecure://127.0.0.1:<app port>` for the tailnet (no Funnel), and
`funnel --bg --https=8443 http://127.0.0.1:8445` for the feed. Funnel allows 443, 8443 and 10000 only.
The app gets 443 because people type it; feed links are pasted once and nobody reads them (owner, 2026-12-18).

## Who gets in
Userspace networking hands every tailnet connection to the container's loopback, so WEB-002 and CTR-005 see a
loopback client. The existing socket-owner check (CAL-014) stays the gate: off, tailnet clients get 403; on,
they reach the app and must log in like anyone. The helper proxy refuses them either way. Login lockout is per
user name (USR-004), so lumping tailnet clients under 127.0.0.1 changes nothing there. Tailscale access rules
(ACLs) can narrow which tailnet devices may reach `tag:autodo`; the guide shows how, autodo doesn't need it.

## Origin and passkeys
`tailscale serve` keeps the browser's `Host`, so the same-origin check (WEB-004) already compares against
`https://autodo.<tailnet>.ts.net`. Tailscale's certificate is publicly trusted: phones need no instance CA, the
page is a secure context (installable, WEB-005), and passkeys work there. A passkey is tied to its host name, so
one made on the LAN name doesn't work on the tailnet name; users add one per name, passwords always work.

## Risk
Whether Google Calendar and Proton Calendar fetch from port 8443 is not documented. Checked during the build with
a real feed; if one can't, the ports swap (app on 8443, feed stays on 443) and the spec deltas follow.
