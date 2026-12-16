# platform/web-access Specification

## Purpose

Defines how the dashboard is served: over HTTPS only, to the local machine and the home LAN only, with strict browser security settings and no resources loaded from anywhere else.

## Requirements

### Requirement: WEB-001 HTTPS only
`autodo run` SHALL serve the app and its API only over HTTPS, with the instance's own certificate (CTR-004). No
plain HTTP SHALL be served on any port.

#### Scenario: WEB-001.a Missing certificate
- **WHEN** `autodo run` cannot create or read the server certificate or key in `/state/tls`
- **THEN** it SHALL exit non-zero without listening, naming the file and the reason

#### Scenario: WEB-001.b Only TLS is spoken
- **GIVEN** the server is running with a certificate
- **WHEN** a client connects over HTTPS, and another sends a plain HTTP request to the same port
- **THEN** the HTTPS client SHALL get the app's entry page, and the plain HTTP request SHALL get no content of
  the app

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

### Requirement: WEB-003 Browser security and no external resources
Every response SHALL carry a content security policy that allows resources only from the instance itself and no
inline scripts or styles, SHALL forbid framing except a paper's own file by the instance itself, SHALL show a paper's own file only
when its type cannot run code, SHALL send no referrer to other sites, and SHALL disable content sniffing. The entry page and every API answer SHALL not be
cached. Nothing the app loads SHALL come from another host.

#### Scenario: WEB-003.a Security headers
- **WHEN** the entry page, a built file of the app or an API answer other than a paper's own file is requested
- **THEN** the response SHALL include `Content-Security-Policy` with `default-src 'self'` and
  `frame-ancestors 'none'`, `Referrer-Policy: same-origin` and `X-Content-Type-Options: nosniff`, and the
  entry page and every API answer SHALL include `Cache-Control: no-store`

#### Scenario: WEB-003.b Nothing is loaded from elsewhere
- **WHEN** a browser sets up a fresh instance and then opens Today, Mail, Papers, Money, Find and every
  section of the Back office
- **THEN** every resource the browser requests SHALL be served by the instance itself

#### Scenario: WEB-003.c A paper is framed by autodo only
- **GIVEN** a filed PDF paper
- **WHEN** its own file is requested
- **THEN** the response SHALL include `Content-Security-Policy` with `default-src 'self'` and
  `frame-ancestors 'self'`, `X-Frame-Options: SAMEORIGIN`, `X-Content-Type-Options: nosniff` and no caching,
  and the opened paper in Papers SHALL show the file in its frame

#### Scenario: WEB-003.d A paper that could run code is only downloaded
- **GIVEN** a filed paper whose type is not a PDF, plain text or a PNG, JPEG, GIF or WebP picture, such as a
  web page, an SVG drawing, a script or XML that came with a mail
- **WHEN** its own file is requested
- **THEN** the response SHALL be `application/octet-stream` with `Content-Disposition: attachment`, a
  `Content-Security-Policy` with `sandbox` and `frame-ancestors 'none'` and `X-Frame-Options: DENY`, and the
  opened paper SHALL not show it in a frame or as a picture

### Requirement: WEB-004 Cross-site requests are refused
Every request that changes state (every method other than `GET`, `HEAD` and `OPTIONS`, including logging in and
out, setting up, recovery, logins and settings) SHALL be accepted only when its `Origin` header, or failing that
its `Referer` header, names the instance's own origin.

#### Scenario: WEB-004.a Foreign or missing origin
- **WHEN** a `POST /api/firstrun/login` arrives with an `Origin` of another site, or with neither `Origin` nor
  `Referer`
- **THEN** it SHALL be refused with `403 Forbidden` and SHALL have no effect

### Requirement: WEB-005 Installable as an app
The entry page SHALL link a web app manifest served by the instance itself, which names the app autodo, starts it
at `/` in its own window and gives the autodo mark as its icon, so that a browser that trusts the instance's
certificate can install autodo as an app. The manifest and its icons SHALL be served without a login, also before
setup. The app SHALL register no service worker and cache nothing in the browser, and the content security policy
SHALL stay as WEB-003 sets it.

#### Scenario: WEB-005.a The browser can install autodo
- **GIVEN** a set-up instance and a browser that accepts its certificate
- **WHEN** the browser opens the login page, and again after logging in
- **THEN** the browser SHALL report no reason that keeps it from installing the app, the manifest SHALL name
  autodo, start at `/` with display `standalone`, and its icons SHALL be served by the instance

#### Scenario: WEB-005.b Manifest without a login, nothing cached
- **WHEN** the manifest and its icons are requested without a session, on a set-up and on an unclaimed instance
- **THEN** they SHALL be served with the security headers of WEB-003, and the app SHALL register no service worker
