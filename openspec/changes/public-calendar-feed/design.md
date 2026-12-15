# Design: public-calendar-feed

## D1 A second, tiny server
The feed-only listener is its own ASGI app with one route, run by the same process on `calendar.public_port`
(default `8445`; the app itself already uses `8443` in the container and on the host) only while a user has the public feed on. It shares the feed builder of `calendar_feed.py`
(CAL-003, CAL-004) and nothing else: no session middleware, no static files, no API router, its own 404 body.
HTTPS: Tailscale Funnel terminates TLS with the `ts.net` certificate and forwards plain HTTP to the port on the
host, so the listener speaks plain HTTP and binds to the container's port published only to the host.

## D2 Tailscale Funnel
`tailscale funnel --bg --https=8443 http://127.0.0.1:8445` on the household server publishes
`https://<host>.<tailnet>.ts.net:8443/`, forwarding to the listener's port, which the container publishes on the
host's loopback only (`-p 127.0.0.1:8445:8445`). The app
stays on `tailscale serve` 443 (tailnet only). Funnel allows public ports 443, 8443 and 10000; 8443 is used
because 443 is the app's (`tailscale serve`). To check on the NAS (spike S3 of the server plan): Funnel next to `serve`, the client
address autodo sees (Funnel's proxy; `--proxy-protocol` if the real address is wanted), and that Proton's and
Google's fetchers accept the certificate.

## D3 Rate limit and audit
A token bucket per token (60 per hour) in memory; every fetch writes an audit row (time, client, `public`).

## What leaves the machine
The feed's titles (or only `autodo`), times, place and area names go to the calendar service that fetches it.
autodo makes no outbound call for this.
