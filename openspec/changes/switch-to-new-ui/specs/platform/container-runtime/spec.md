## MODIFIED Requirements

### Requirement: CTR-002 `autodo run` starts the instance
`autodo run` SHALL check the storage (CTR-003), prepare TLS (CTR-004) and the setup token (CTR-008), and then, in one process, serve the app and its API over HTTPS on port 8443 on every container interface and run the scheduler (CTR-006). It SHALL log to standard output, including the URL `https://localhost:8443/` and the SHA-256 fingerprint of the instance CA. On `SIGTERM` it SHALL stop within 10 seconds and exit 0.

#### Scenario: CTR-002.a Start-up
- **GIVEN** a valid `/state` mount
- **WHEN** `autodo run` starts
- **THEN** the log SHALL show the URL and the CA fingerprint, an HTTPS client asking for `/` on port 8443 SHALL be sent to `/setup`, and the scheduler SHALL be running

#### Scenario: CTR-002.b Clean shutdown
- **WHEN** the running instance receives `SIGTERM`
- **THEN** it SHALL stop accepting connections, stop the scheduler as in CTR-006.c, and exit 0 within 10 seconds

### Requirement: CTR-004 The instance's own certificate authority
On start, `autodo run` SHALL make sure `/state/tls` holds a CA, created once and then kept, and a server certificate signed by it for `localhost`, `127.0.0.1`, `::1` and every name in `computer.hostnames` (SET-011), valid for at most 397 days and reissued when under 30 days remain or the names change. Private keys SHALL be owner-readable only and never served. The `/tls` page, served without login, SHALL show the CA fingerprint, trust instructions per OS, and the CA as PEM and DER.

#### Scenario: CTR-004.a First start creates the CA and certificate
- **GIVEN** an empty `/state`
- **WHEN** `autodo run` starts, and later restarts after `computer.hostnames` was set to `autodo.example.com` and `192.168.1.20`
- **THEN** `/state/tls` SHALL hold a CA certificate and key and a server certificate and key, the first server certificate SHALL name the three defaults, the one after the restart SHALL be signed by the same CA and also name both host names, both key files SHALL be readable by the owner only, and the instance SHALL serve the current certificate

#### Scenario: CTR-004.b Restart keeps the CA and renews when needed
- **GIVEN** an existing CA and server certificate
- **WHEN** the instance restarts with unchanged names and more than 30 days left, and again after the names change, and again with fewer than 30 days left
- **THEN** the first restart SHALL keep both certificates, and each later restart SHALL issue a new server certificate signed by the same, unchanged CA

#### Scenario: CTR-004.c CA download and keys stay private
- **WHEN** a client without a session opens `/tls` and downloads the CA in both formats, and requests any path that would name a private key
- **THEN** the page SHALL show the same fingerprint as the log, both downloads SHALL be the CA certificate, and no response SHALL contain private key material

### Requirement: CTR-005 LAN access is opt-in
LAN access SHALL be off by default and SHALL be switched on with the setting `computer.lan` (SET-011). While it is off, the instance SHALL serve only loopback, the container's default gateway and, with `AUTODO_RUNTIME=wslc`, link-local addresses: where the runtime delivers the host's published connections. Every other client SHALL get `403 Forbidden` before any other handling of the request. While it is on, WEB-002 SHALL apply.

#### Scenario: CTR-005.a LAN off
- **GIVEN** LAN access was never switched on and the container's default gateway is `172.17.0.1`
- **WHEN** requests arrive from `127.0.0.1`, `172.17.0.1` and `192.168.1.20`
- **THEN** the first two SHALL be handled normally, and the request from `192.168.1.20` SHALL get `403 Forbidden` with no content of the app

#### Scenario: CTR-005.b LAN on
- **GIVEN** LAN access is on
- **WHEN** requests arrive from `192.168.1.20` and from `203.0.113.7`
- **THEN** the first SHALL be handled normally and the second SHALL get `403 Forbidden`, as in WEB-002

#### Scenario: CTR-005.c LAN off on `wslc`
- **GIVEN** LAN access is off, `AUTODO_RUNTIME=wslc` and the container's default gateway is `172.17.0.1`
- **WHEN** requests arrive from `169.254.73.254` and from `192.168.1.20`
- **THEN** the first SHALL be handled normally and the second SHALL get `403 Forbidden`; and without `AUTODO_RUNTIME=wslc`, a request from `169.254.73.254` SHALL get `403 Forbidden`

### Requirement: CTR-008 First-run setup token
While the instance has no vault, each start of `autodo run` SHALL print a new random setup token of at least 128 bits to the log, keep only its hash, and send every page request except `/setup`, `/tls` with its CA downloads, `/healthz` and the app's built files to `/setup`, and refuse every API request but setting up. A valid token SHALL open setting up (CFG-020). Once the vault exists, no token SHALL be printed and `/setup` SHALL answer `404`. Repeated wrong tokens SHALL lock `/setup` for a while.

#### Scenario: CTR-008.a Token on first start
- **GIVEN** a `/state` with no vault
- **WHEN** `autodo run` starts
- **THEN** the log SHALL contain one line with the setup token, and no file in `/state` SHALL contain the token itself

#### Scenario: CTR-008.b Unclaimed instance redirects to setup
- **GIVEN** an unclaimed instance
- **WHEN** a client requests `/`, `/login` or `/api/shell`
- **THEN** the first two SHALL be redirected to `/setup` and the API SHALL answer `409` with the code
  `not_set_up`, while `/setup`, `/tls`, the CA downloads, `/healthz` and the app's built files SHALL be served

#### Scenario: CTR-008.c Claiming the instance
- **WHEN** a client submits the current token and completes setting up
- **THEN** the vault SHALL exist, a session SHALL be started for the new user, `/setup` SHALL answer `404` from then on, and later starts SHALL print no token

#### Scenario: CTR-008.d Wrong token and lockout
- **WHEN** a client submits a wrong token, and then four more wrong tokens within 15 minutes
- **THEN** each attempt SHALL show the same generic error and create nothing, and after the fifth `/setup` SHALL refuse every attempt for 15 minutes, including one with the right token, also across a restart

#### Scenario: CTR-008.e Restart before claiming
- **GIVEN** an unclaimed instance whose log showed a token
- **WHEN** the instance restarts and a client submits the old token
- **THEN** the old token SHALL be refused, and the new token in the log SHALL work

#### Scenario: CTR-008.f Users already exist
- **GIVEN** a `/state` whose storage backend already holds a vault
- **WHEN** `autodo run` starts
- **THEN** no setup token SHALL be printed, `/setup` SHALL answer `404`, and a request for `/` without a session SHALL be sent to `/login` as in API-007
