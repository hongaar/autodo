## MODIFIED Requirements

### Requirement: CAL-014 Tailnet devices stay out
While the feed's Tailscale runs, autodo SHALL check every client that connects from the container's loopback, to the app or to a proxy autodo runs for a helper program, for whether the feed's Tailscale holds the other end of its connection, without asking Tailscale, and SHALL refuse one that Tailscale holds, or one it cannot check. Other clients SHALL be handled as before.

#### Scenario: CAL-014.a A tailnet device is refused
- **GIVEN** `alex`'s public feed is on, Funnel is up, and the fake Tailscale forwards the tailnet device `laptop` to the app's loopback port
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
