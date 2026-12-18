## MODIFIED Requirements

### Requirement: CAL-009 Tailscale publishes the listener
While a Tailscale key is stored and any user has the public feed on or the instance is open on the tailnet (WEB-006), autodo SHALL run Tailscale in the container as the device `autodo` in userspace networking mode. While a public feed is on, Funnel SHALL forward public port 8443 to the feed-only listener, which binds `127.0.0.1` only. The public URL SHALL be the device's `ts.net` name, port 8443 and `/feed/<token>.ics`. Funnel going up or down SHALL be audited.

#### Scenario: CAL-009.a Up with the switch
- **GIVEN** a stored key and a fake Tailscale that records its commands
- **WHEN** `alex` turns on the public feed
- **THEN** Tailscale SHALL be started with that key and the hostname `autodo`, Funnel SHALL be turned on for 8443 to the listener's port, and the public URL SHALL be `https://autodo.example-tailnet.ts.net:8443/feed/<token>.ics`

#### Scenario: CAL-009.b Down with the switch
- **GIVEN** `alex`'s public feed is on and Tailscale is running
- **WHEN** `alex` turns it off and no other user has it on
- **THEN** Funnel SHALL be turned off, Tailscale SHALL be stopped, and the audit log SHALL record it

#### Scenario: CAL-009.c Only through the proxy
- **WHEN** Tailscale is started
- **THEN** it SHALL get autodo's host-checking proxy as `HTTPS_PROXY`, relays only (`TS_DEBUG_ALWAYS_USE_DERP`), and `--no-logs-no-support`, and that proxy SHALL refuse every host but Tailscale's coordination server and relays and `acme-v02.api.letsencrypt.org`

### Requirement: CAL-010 The key when it is needed
When a user turns on the public feed, or "Open from anywhere" in Connections, and no Tailscale key is stored, autodo SHALL ask for one first, with a link to `https://autodo.now/docs/calendar-feed#tailscale-key`. The key SHALL be a write-only credential (CON-003), shown in Connections as "Tailscale key" in the Tailscale group, where it can be changed or removed. Without a key, the public feed SHALL stay off.

#### Scenario: CAL-010.a Asked once
- **GIVEN** no key is stored
- **WHEN** `alex` turns on "Also for Proton or Google Calendar"
- **THEN** the Calendar SHALL ask for the key, and once `alex` pastes one the public feed SHALL be on; when `sam` turns it on later, no key SHALL be asked

#### Scenario: CAL-010.b The key is never shown again
- **GIVEN** the key `tskey-auth-test-0123456789` is stored
- **WHEN** a user opens Connections and the Calendar, and Tailscale refuses the key with a message that echoes it
- **THEN** no API answer, audit entry or log line SHALL contain `tskey-auth-test-0123456789`

### Requirement: CAL-013 Pause from Connections
The "Calendar feed" row of the Tailscale group in Connections SHALL pause the public feed for everyone, keeping the key and every user's switch and link. While paused, autodo SHALL turn Funnel off and stop the feed-only listener, and stop Tailscale unless the instance is open on the tailnet; the row and the Calendar SHALL say the feed is paused, and `calendar-feed` SHALL pass. Turning it on again SHALL publish the same links. Both SHALL be audited.

#### Scenario: CAL-013.a Paused
- **GIVEN** `alex`'s public feed is on and Funnel is up
- **WHEN** `alex` pauses it on the Tailscale row in Connections
- **THEN** Funnel SHALL be turned off, Tailscale stopped and nothing SHALL listen on port `8445`, `alex`'s Calendar SHALL say the feed is paused, and the audit log SHALL record the pause by `alex`

#### Scenario: CAL-013.b On again with the same link
- **GIVEN** the public feed is paused
- **WHEN** `alex` turns it on again in Connections
- **THEN** Tailscale SHALL be started with the stored key, Funnel SHALL be turned on, and `alex`'s public URL SHALL answer with a calendar as it did before the pause

#### Scenario: CAL-013.c Paused is healthy
- **GIVEN** a public feed is on and the feed is paused
- **WHEN** the health checks run
- **THEN** `calendar-feed` SHALL pass and say the feed is paused

### Requirement: CAL-014 Tailnet devices stay out
While Tailscale runs, autodo SHALL check every client that connects from the container's loopback, to the app or to a proxy autodo runs for a helper program, for whether Tailscale holds the other end of its connection, without asking Tailscale. Unless the instance is open on the tailnet (WEB-006), the app SHALL refuse one that Tailscale holds or one it cannot check. The proxy SHALL always refuse them. Other clients SHALL be handled as before.

#### Scenario: CAL-014.a A tailnet device is refused
- **GIVEN** `alex`'s public feed is on, Funnel is up, "Open on your tailnet" is off, and the fake Tailscale forwards the tailnet device `laptop` to the app's loopback port
- **WHEN** `laptop` asks the app for its login page
- **THEN** the answer SHALL be `403 Forbidden`

#### Scenario: CAL-014.b A local client is served
- **GIVEN** `alex`'s public feed is on and Funnel is up
- **WHEN** a loopback client of the app's own asks for the login page, and the public feed's URL is fetched
- **THEN** both SHALL be answered as without Tailscale

#### Scenario: CAL-014.c The proxy refuses a tailnet device
- **GIVEN** the feed's Tailscale is running and the fake Tailscale forwards the tailnet device `laptop` to the proxy Tailscale uses
- **WHEN** `laptop` opens a connection to that proxy
- **THEN** the proxy SHALL close it without reading a request, and SHALL refuse a client it cannot check the same way

#### Scenario: CAL-014.d A burst of local requests is served
- **GIVEN** `alex`'s public feed is on and Funnel is up
- **WHEN** a loopback client of the app's own sends 30 requests at once
- **THEN** every answer SHALL be as without Tailscale, and Tailscale SHALL be asked about none of them

#### Scenario: CAL-014.e Open on the tailnet
- **GIVEN** "Open on your tailnet" is on and the fake Tailscale forwards the tailnet device `laptop` to the app's loopback port and to the proxy
- **WHEN** `laptop` asks the app for its login page, and opens a connection to the proxy
- **THEN** the app SHALL answer with the login page, and the proxy SHALL close the connection without reading a request

### Requirement: CAL-016 Funnel forwards to the listener only
Tailscale SHALL serve nothing but Funnel on 8443 to the feed-only listener and, while the instance is open on the tailnet, port 443 to the app for the tailnet only: other serve settings kept in its state SHALL be cleared first, and Funnel SHALL be turned on only once the listener listens.

#### Scenario: CAL-016.a Only the listener, once it listens
- **GIVEN** a stored key and a fake Tailscale that records its commands
- **WHEN** `alex` turns on the public feed while another program holds the listener's port, and then that program lets go of it
- **THEN** Funnel SHALL not be turned on while the port is held, and once the listener has the port Tailscale's serve settings SHALL be reset before Funnel is turned on for 8443 to it

#### Scenario: CAL-016.b Feed and tailnet together
- **GIVEN** "Open on your tailnet" is on and Tailscale serves the app on 443
- **WHEN** `alex` turns on the public feed, and later turns it off
- **THEN** the app SHALL stay served on 443 to the tailnet throughout, Funnel SHALL be on 8443 only while the feed is on, and Tailscale SHALL keep running
