## MODIFIED Requirements

### Requirement: CTR-005 LAN access is opt-in
LAN access SHALL be off by default and SHALL be switched on the settings page (CFG-003). While it is off, the instance SHALL serve only loopback, the container's default gateway and, with `AUTODO_RUNTIME=wslc`, link-local addresses: where the runtime delivers the host's published connections. Every other client SHALL get `403 Forbidden` before any page logic runs. While it is on, WEB-002 SHALL apply.

#### Scenario: CTR-005.a LAN off
- **GIVEN** LAN access was never switched on and the container's default gateway is `172.17.0.1`
- **WHEN** requests arrive from `127.0.0.1`, `172.17.0.1` and `192.168.1.20`
- **THEN** the first two SHALL be handled normally, and the request from `192.168.1.20` SHALL get `403 Forbidden` with no dashboard content

#### Scenario: CTR-005.b LAN on
- **GIVEN** LAN access is on
- **WHEN** requests arrive from `192.168.1.20` and from `203.0.113.7`
- **THEN** the first SHALL be handled normally and the second SHALL get `403 Forbidden`, as in WEB-002

#### Scenario: CTR-005.c LAN off on `wslc`
- **GIVEN** LAN access is off, `AUTODO_RUNTIME=wslc` and the container's default gateway is `172.17.0.1`
- **WHEN** requests arrive from `169.254.73.254` and from `192.168.1.20`
- **THEN** the first SHALL be handled normally and the second SHALL get `403 Forbidden`; and without `AUTODO_RUNTIME=wslc`, a request from `169.254.73.254` SHALL get `403 Forbidden`
