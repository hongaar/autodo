## MODIFIED Requirements

### Requirement: WEB-002 Local and LAN clients only
The server SHALL answer only clients whose address is loopback, private IPv4 (RFC 1918), IPv6 unique-local, or
link-local. Any other client SHALL get `403 Forbidden` before any other handling of the request. The feed-only
listener (CAL-006) is a separate server and the one exception.

#### Scenario: WEB-002.a Local and LAN clients are served
- **WHEN** requests arrive from `127.0.0.1`, `::1`, `192.168.1.20`, `10.0.0.5`, `172.16.4.4`, `fd12::1` or `fe80::1`
- **THEN** they SHALL be handled normally

#### Scenario: WEB-002.b Other clients are refused
- **WHEN** a request for `/login` or `/api/shell` arrives from a public address such as `203.0.113.7` or
  `2001:db8::1`
- **THEN** the response SHALL be `403 Forbidden` with no content of the app

#### Scenario: WEB-002.c The public feed does not open the app
- **GIVEN** a user's public feed is on
- **WHEN** a request for `/feed/<that token>.ics` arrives at the app's own server from `203.0.113.7`
- **THEN** the response SHALL be `403 Forbidden`
