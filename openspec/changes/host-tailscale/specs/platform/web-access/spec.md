## ADDED Requirements

### Requirement: WEB-008 Through the host's own Tailscale
When Tailscale on the computer that runs autodo, not autodo's own (WEB-006), serves the app to the tailnet with
`tailscale serve`, a page opened at that device's `ts.net` name SHALL be handled like a page opened at any other
name in `computer.hostnames`: served with LAN access on or off, logging in when the `Origin` names that page, and
adding passkeys for that name. Without the name in `computer.hostnames`, passkeys SHALL be refused there as on any
other unlisted name.

#### Scenario: WEB-008.a A phone through the NAS's Tailscale
- **GIVEN** LAN access is off, "Open on your tailnet" is off, `computer.hostnames` holds `nas.example-tailnet.ts.net`, and a proxy on the host forwards a tailnet device from the container's gateway, keeping the host name and adding `X-Forwarded-For` and `Tailscale-User-Login` as `tailscale serve` does
- **WHEN** the device opens the login page at `https://nas.example-tailnet.ts.net`, logs in as `alex` with that `Origin`, and adds a passkey
- **THEN** the login page SHALL be served, the login SHALL succeed, the passkey SHALL be added for `nas.example-tailnet.ts.net`, and a login with the `Origin` `https://evil.example` SHALL get `403 Forbidden`

#### Scenario: WEB-008.b The name is not in Host names
- **GIVEN** the same proxy and `computer.hostnames` without `nas.example-tailnet.ts.net`
- **WHEN** `alex` logs in at `https://nas.example-tailnet.ts.net` and asks to add a passkey
- **THEN** the login SHALL succeed and adding the passkey SHALL be refused with `no_host_name`
