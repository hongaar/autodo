# platform/web-access Specification

## Purpose

Defines how the dashboard is served: over HTTPS only, to the local machine and the home LAN only, with strict browser security settings and no resources loaded from anywhere else.

## Requirements

### Requirement: WEB-001 HTTPS only
`autodo run` SHALL serve the dashboard only over HTTPS, with the instance's own certificate (CTR-004). No plain HTTP SHALL be served on any port.

#### Scenario: WEB-001.a Missing certificate
- **WHEN** `autodo run` cannot create or read the server certificate or key in `/state/tls`
- **THEN** it SHALL exit non-zero without listening, naming the file and the reason

#### Scenario: WEB-001.b Only TLS is spoken
- **GIVEN** the server is running with a certificate
- **WHEN** a client connects over HTTPS, and another sends a plain HTTP request to the same port
- **THEN** the HTTPS client SHALL get the login or setup page, and the plain HTTP request SHALL get no dashboard content

### Requirement: WEB-002 Local and LAN clients only
The server SHALL answer only clients whose address is loopback, private IPv4 (RFC 1918), IPv6 unique-local, or link-local. Any other client SHALL get `403 Forbidden` before any page logic runs.

#### Scenario: WEB-002.a Local and LAN clients are served
- **WHEN** requests arrive from `127.0.0.1`, `::1`, `192.168.1.20`, `10.0.0.5`, `172.16.4.4`, `fd12::1` or `fe80::1`
- **THEN** they SHALL be handled normally

#### Scenario: WEB-002.b Other clients are refused
- **WHEN** a request arrives from a public address such as `203.0.113.7` or `2001:db8::1`
- **THEN** the response SHALL be `403 Forbidden` with no dashboard content, even on the login page

### Requirement: WEB-003 Browser security and no external resources
Every response SHALL carry a content security policy that allows resources only from the dashboard itself and no inline scripts, SHALL forbid framing, SHALL send no referrer to other sites, and SHALL disable content sniffing. Pages behind the login, the setup wizard and the recovery pages SHALL not be cached. No page SHALL reference a resource on another host.

#### Scenario: WEB-003.a Security headers
- **WHEN** any page or asset is requested
- **THEN** the response SHALL include `Content-Security-Policy` with `default-src 'self'` and `frame-ancestors 'none'`, `Referrer-Policy: same-origin` and `X-Content-Type-Options: nosniff`, and every page behind the login, every setup wizard page and every recovery page SHALL include `Cache-Control: no-store`

#### Scenario: WEB-003.b Nothing is loaded from elsewhere
- **WHEN** a browser goes through the setup wizard and then opens the home page, the settings page, the users page, the audit log and the health page
- **THEN** every resource the browser requests SHALL be served by the dashboard itself

### Requirement: WEB-004 Cross-site requests are refused
Every request that changes state (every `POST`, including login, logout, the setup wizard, recovery, users, settings and starting a job) SHALL be accepted only when its `Origin` header, or failing that its `Referer` header, names the dashboard's own origin.

#### Scenario: WEB-004.a Foreign or missing origin
- **WHEN** a form post arrives with an `Origin` of another site, or with neither `Origin` nor `Referer`
- **THEN** it SHALL be refused with `403 Forbidden` and SHALL have no effect
