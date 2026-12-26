# platform/web-access Specification

## Purpose

Defines how the dashboard is served: over HTTPS only, to the local machine, the home LAN and, opt-in, the household's tailnet, with strict browser security settings and no resources loaded from anywhere else.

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
inline scripts or styles, SHALL forbid framing, SHALL show a paper's own file only
when its type cannot run code, SHALL send no referrer to other sites, and SHALL disable content sniffing. The entry page and every API answer SHALL not be
cached. Nothing the app loads SHALL come from another host.

#### Scenario: WEB-003.a Security headers
- **WHEN** the entry page, a built file of the app or an API answer is requested
- **THEN** the response SHALL include `Content-Security-Policy` with `default-src 'self'` and
  `frame-ancestors 'none'`, `Referrer-Policy: same-origin` and `X-Content-Type-Options: nosniff`, and the
  entry page and every API answer SHALL include `Cache-Control: no-store`

#### Scenario: WEB-003.b Nothing is loaded from elsewhere
- **WHEN** a browser sets up a fresh instance and then opens Today, Mail, Papers, Money, Find and every
  section of the Back office
- **THEN** every resource the browser requests SHALL be served by the instance itself

#### Scenario: WEB-003.c A paper opens on its own
- **GIVEN** a filed PDF paper that came as `bill-november.pdf`
- **WHEN** `Open the original` is pressed on the opened paper
- **THEN** its own file SHALL open in a new tab under that name, with `Content-Disposition: inline`,
  `frame-ancestors 'none'`, `X-Content-Type-Options: nosniff` and no caching, and autodo SHALL stay on the paper

#### Scenario: WEB-003.d A paper that could run code is only downloaded
- **GIVEN** a filed paper whose type is not a PDF, plain text or a PNG, JPEG, GIF or WebP picture, such as a
  web page, an SVG drawing, a script or XML that came with a mail
- **WHEN** its own file is requested
- **THEN** the response SHALL be `application/octet-stream` with `Content-Disposition: attachment`, a
  `Content-Security-Policy` with `sandbox` and `frame-ancestors 'none'` and `X-Frame-Options: DENY`, and the
  browser SHALL save it instead of showing it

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

### Requirement: WEB-006 Open on your tailnet
The setting `computer.tailnet` SHALL be off by default. Turning it on SHALL need a stored Tailscale key. While on, autodo SHALL run Tailscale as the device `autodo`, within the limits of CAL-009.c and apart from the calendar feed's, and serve the app to the tailnet only, never through Funnel, on port 443 of the device's `ts.net` name, which SHALL then be an origin of the instance. Tailnet devices SHALL still log in. Turning it on or off SHALL be audited.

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
- **THEN** the app SHALL no longer be served on the tailnet, Tailscale SHALL be stopped, and the audit log SHALL record it; with a public feed on, only the feed's Tailscale SHALL keep running

#### Scenario: WEB-006.d A tailnet device logs in
- **GIVEN** "Open on your tailnet" is on and the fake Tailscale forwards the tailnet device `phone` to the app
- **WHEN** `phone` asks for `/api/shell`, then logs in as `alex` with an `Origin` of `https://autodo.example-tailnet.ts.net`
- **THEN** the first SHALL get `401` as without Tailscale, the login SHALL succeed, and a login with the `Origin` `https://evil.example` SHALL get `403 Forbidden`

#### Scenario: WEB-006.e Never public
- **GIVEN** "Open on your tailnet" and a public feed are both on
- **WHEN** Tailscale's serve settings are read
- **THEN** the device `autodo` SHALL serve the app on port 443 to the tailnet and have no Funnel, and only the device `autodo-feed` SHALL have Funnel, to the feed-only listener only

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

### Requirement: WEB-008 The app may use passkeys here
The instance SHALL serve `/.well-known/assetlinks.json` without a login, also before setup, naming the Android app
`now.autodo.app` with the SHA-256 fingerprints of its release signing certificates and the relation
`delegate_permission/common.get_login_creds`. The file SHALL carry no instance data. A passkey that the phone signed
for that app, by its certificate's hash, SHALL count as signed on the page; one signed for another app SHALL not.

#### Scenario: WEB-008.a Served without a login
- **WHEN** `/.well-known/assetlinks.json` is requested without a session, on a set-up and on an unclaimed instance
- **THEN** it SHALL be JSON naming `now.autodo.app`, its signing fingerprints and `get_login_creds`, with the security headers of WEB-003

#### Scenario: WEB-008.b The same on every instance
- **WHEN** it is requested from two instances with different names and users
- **THEN** both answers SHALL be identical

#### Scenario: WEB-008.c Signed by the app
- **GIVEN** `alex` is logged in in the app on `https://autodo.example.com`
- **WHEN** `alex` adds a passkey that the phone signed for `now.autodo.app` with a certificate the file names, and later logs in with it
- **THEN** both SHALL work, and the same signed for an app with any other certificate SHALL be refused

### Requirement: WEB-009 Back on the tailnet after a restart
While "Open on your tailnet" (WEB-006) is on, a restarted autodo SHALL serve the app on the tailnet while it is still locked, with the sign-in Tailscale kept and no key. It SHALL try again until the app is served there or someone logs in.

#### Scenario: WEB-009.a Back while locked
- **GIVEN** "Open on your tailnet" was on when autodo stopped, and Tailscale cannot be reached at first
- **WHEN** autodo starts, Tailscale can be reached again, and `alex` logs in over the tailnet
- **THEN** Tailscale SHALL be started with no key and the app served on the tailnet while autodo is locked, the calendar feed SHALL not be, the login SHALL unlock autodo, and it SHALL not interrupt the app on the tailnet

#### Scenario: WEB-009.b Off stays off
- **GIVEN** "Open on your tailnet" was turned off, or the Tailscale key was removed, before autodo stopped
- **WHEN** autodo starts
- **THEN** Tailscale SHALL not be started

#### Scenario: WEB-009.c Tailscale forgot the device
- **GIVEN** "Open on your tailnet" is on and the device was removed in Tailscale
- **WHEN** autodo starts, and `alex` logs in over the home network
- **THEN** the app SHALL not be on the tailnet before the login and autodo SHALL stop trying, and after it the app SHALL be served there with the stored key
