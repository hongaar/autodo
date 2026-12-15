# Design: calendar-feed-tailscale

## D1 How tailscaled runs
`tailscaled --tun=userspace-networking --statedir=/state/tailscale --socket=<run dir>/tailscaled.sock
--no-logs-no-support`, with `HTTPS_PROXY` set to autodo's `ConnectProxy` and `TS_DEBUG_ALWAYS_USE_DERP=true`.
Then `tailscale up --authkey=<key> --hostname=autodo` and `tailscale funnel --bg --https=443
http://127.0.0.1:<calendar.public_port>`. Userspace mode needs no TUN device and no added capability. The
container keeps its image contract (CTR-009).
- **Start:** when the listener starts (CAL-005.a) and a key is stored.
- **Stop:** `tailscale funnel --https=443 off`, then stop `tailscaled`, when the listener stops.
- **Status:** `tailscale status --json` gives the node's DNS name, for the public URL, and tells whether Funnel is
  on. The `calendar-feed` health check reads it.

## D2 Hosts
The `ConnectProxy` allowlist is `controlplane.tailscale.com`, `login.tailscale.com` and the suffix
`.tailscale.com`, for the relays. `Allowlist` gains suffix entries for this. With always-use-DERP, Funnel
traffic reaches the node through a relay over that proxy. What still leaves without a check is the UDP that
`tailscaled` sends to the relays' STUN port. The P1 sentence names exactly that.

To check while building: that DERP over `HTTPS_PROXY` carries Funnel traffic with always-use-DERP, and how much
UDP is sent.

## D3 The key
An auth key from the Tailscale admin console: reusable, pre-authorized and tagged `tag:autodo`. The tailnet
policy must give that tag the `funnel` node attribute. It is stored as a write-only credential (CON-003). If
`tailscale up` refuses the key, health says so, and the switch's sheet offers to paste a new one.

## D4 Image
The static binaries for linux/amd64 come from `pkgs.tailscale.com/stable`, pinned in the Containerfile by
version and SHA-256, and copied into `/usr/local/bin`. That adds about 30 MB. The release's SBOM lists them.
