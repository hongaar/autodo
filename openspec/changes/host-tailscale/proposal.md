## Why
A household that already runs Tailscale on its NAS wants to open autodo through that Tailscale, with its own
`ts.net` name and certificate, instead of switching on autodo's own Tailscale (WEB-006). `tailscale serve` on the
NAS passes the browser's host name on and reaches autodo from the host, so autodo already serves it once the name is
in **Host names**. Nothing guards that today: a later change to the client, origin or passkey checks could break it
unnoticed.

## What changes
- web-access: new WEB-008 "Through the host's own Tailscale". A page opened at a `ts.net` name in
  `computer.hostnames`, through a proxy on the host that keeps the host name like `tailscale serve`, is served with
  LAN access off, logs in, passes the origin check and can add a passkey for that name.
- The NAS guide (`site/docs/nas.md#tailnet`) gets this as a second route, and Host names in Settings says a
  `ts.net` name goes there.

## Constitution check
- P1: the tailnet is a private network the household controls; LAN and tailnet access stay opt-in (the owner runs
  `tailscale serve` on their own NAS, never Funnel), over HTTPS with a login. No new outbound host.
- P2, P5: nothing new is stored or sent.

## Scenarios
WEB-008.a, WEB-008.b
