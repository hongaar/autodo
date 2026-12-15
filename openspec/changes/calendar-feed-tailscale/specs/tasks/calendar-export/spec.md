## REMOVED Requirements

### Requirement: CAL-008 How to publish it
**Reason**: autodo publishes the listener itself (CAL-009); no command is run or shown.
**Migration**: none; CAL-012 says where to paste the public URL, and the docs article replaces the runbook.

## ADDED Requirements

### Requirement: CAL-009 Tailscale publishes the listener
While any user has the public feed on and a Tailscale auth key is stored, autodo SHALL run Tailscale inside the container, as the tailnet device `autodo` in userspace networking mode, with Funnel on public port 443 forwarding to the feed-only listener. The listener SHALL bind `127.0.0.1` only. When no user has it on, autodo SHALL turn Funnel off and stop Tailscale. The public URL SHALL be the device's `ts.net` name with `/feed/<token>.ics`. Funnel going up or down SHALL be audited.

#### Scenario: CAL-009.a Up with the switch
- **GIVEN** a stored key and a fake Tailscale that records its commands
- **WHEN** `alex` turns on the public feed
- **THEN** Tailscale SHALL be started with that key and the hostname `autodo`, Funnel SHALL be turned on for 443 to the listener's port, and the public URL SHALL be `https://autodo.example-tailnet.ts.net/feed/<token>.ics`

#### Scenario: CAL-009.b Down with the switch
- **GIVEN** `alex`'s public feed is on and Tailscale is running
- **WHEN** `alex` turns it off and no other user has it on
- **THEN** Funnel SHALL be turned off, Tailscale SHALL be stopped, and the audit log SHALL record it

#### Scenario: CAL-009.c Only through the proxy
- **WHEN** Tailscale is started
- **THEN** it SHALL get autodo's host-checking proxy as `HTTPS_PROXY`, relays only (`TS_DEBUG_ALWAYS_USE_DERP`), and `--no-logs-no-support`, and that proxy SHALL refuse every host but Tailscale's coordination server and relays

### Requirement: CAL-010 The key when it is needed
When a user turns on the public feed and no Tailscale auth key is stored, the Calendar SHALL ask for one before turning it on, with a link to the article `https://autodo.now/docs/calendar-feed#tailscale-key` that says how to make it. The key SHALL be a write-only credential (CON-003), shown in Connections as "Tailscale (calendar feed)", where it can be changed or removed. Without a key, the public feed SHALL stay off.

#### Scenario: CAL-010.a Asked once
- **GIVEN** no key is stored
- **WHEN** `alex` turns on "Also for Proton or Google Calendar"
- **THEN** the Calendar SHALL ask for the key, and once `alex` pastes one the public feed SHALL be on; when `sam` turns it on later, no key SHALL be asked

#### Scenario: CAL-010.b The key is never shown again
- **GIVEN** the key `tskey-auth-test-0123456789` is stored
- **WHEN** a user opens Connections and the Calendar, and Tailscale refuses the key with a message that echoes it
- **THEN** no API answer, audit entry or log line SHALL contain `tskey-auth-test-0123456789`

### Requirement: CAL-011 Health of the public feed
A health check `calendar-feed` SHALL warn while any public feed is on but Funnel is not up, and say why: no key, the key refused, Funnel not allowed in the tailnet's policy, or no connection to Tailscale. It SHALL pass when no public feed is on.

#### Scenario: CAL-011.a Funnel not allowed
- **GIVEN** a public feed is on and the fake Tailscale reports that Funnel is not allowed for this device
- **WHEN** the health checks run
- **THEN** `calendar-feed` SHALL warn that Funnel is not allowed, and link to the article `https://autodo.now/docs/calendar-feed`

### Requirement: CAL-012 Where to paste the public URL
The article `https://autodo.now/docs/calendar-feed` on the docs site (#385) SHALL give the one-time steps in the Tailscale admin console, written for users: an auth key tagged `tag:autodo`, and Funnel allowed for that tag. Next to the switch, the Calendar SHALL show the public URL and say where to paste it in Proton Calendar and Google Calendar, with no command to run.

#### Scenario: CAL-012.a Where to paste it
- **GIVEN** `alex` just turned the public feed on
- **WHEN** `alex` opens the calendar app link on the Calendar
- **THEN** it SHALL show the public URL and say where to paste it in Proton Calendar and Google Calendar, and it SHALL show no command to run
