## ADDED Requirements

### Requirement: WEB-006 Open on your tailnet
The setting `computer.tailnet` SHALL be off by default. Turning it on SHALL need a stored Tailscale key. While on, autodo SHALL run Tailscale (CAL-009) and serve the app to the tailnet only, never through Funnel, on port 443 of the device's `ts.net` name, which SHALL then be an origin of the instance. Tailnet devices SHALL still log in. Turning it on or off SHALL be audited.

#### Scenario: WEB-006.a On with a key
- **GIVEN** a stored key, no public feed and a fake Tailscale that records its commands
- **WHEN** `alex` turns on "Open on your tailnet"
- **THEN** Tailscale SHALL be started with the hostname `autodo`, the app SHALL be served on the tailnet at port 443 and not through Funnel, This installation SHALL show `https://autodo.example-tailnet.ts.net`, and the audit log SHALL record it by `alex`

#### Scenario: WEB-006.b No key
- **GIVEN** no Tailscale key is stored
- **WHEN** a user turns on "Open on your tailnet"
- **THEN** it SHALL be refused with the code `no_tailscale_key`, and Tailscale SHALL not be started

#### Scenario: WEB-006.c Off again
- **GIVEN** "Open on your tailnet" is on and no public feed is on
- **WHEN** `alex` turns it off
- **THEN** the app SHALL no longer be served on the tailnet, Tailscale SHALL be stopped, and the audit log SHALL record it; with a public feed on, Tailscale SHALL keep running for the feed only

#### Scenario: WEB-006.d A tailnet device logs in
- **GIVEN** "Open on your tailnet" is on and the fake Tailscale forwards the tailnet device `phone` to the app
- **WHEN** `phone` asks for `/api/shell`, then logs in as `alex` with an `Origin` of `https://autodo.example-tailnet.ts.net`
- **THEN** the first SHALL get `401` as without Tailscale, the login SHALL succeed, and a login with the `Origin` `https://evil.example` SHALL get `403 Forbidden`

#### Scenario: WEB-006.e Never public
- **GIVEN** "Open on your tailnet" and a public feed are both on
- **WHEN** Tailscale's serve settings are read
- **THEN** Funnel SHALL be on for port 8443 to the feed-only listener only, and port 443 SHALL be served to the tailnet without Funnel

### Requirement: WEB-007 Health of the tailnet
A health check `tailnet` SHALL warn while "Open on your tailnet" is on but the app is not served on the tailnet, and say why: no key, the key refused, or no connection to Tailscale. It SHALL pass while the switch is off.

#### Scenario: WEB-007.a Key refused
- **GIVEN** "Open on your tailnet" is on and the fake Tailscale refuses the key
- **WHEN** the health checks run
- **THEN** `tailnet` SHALL warn that the key was refused, and link to the article `https://autodo.now/docs/nas#tailnet`

#### Scenario: WEB-007.b Off is healthy
- **GIVEN** "Open on your tailnet" is off
- **WHEN** the health checks run
- **THEN** `tailnet` SHALL pass
