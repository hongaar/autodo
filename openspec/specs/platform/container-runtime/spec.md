# platform/container-runtime Specification

## Purpose

Runs a whole autodo instance as one container (ADR 0005): the production image contract, `autodo run` with its storage checks, the instance's own certificate authority, opt-in LAN access, the in-process scheduler, the health probe, and claiming a fresh instance from the browser with a one-time setup token.

## Requirements

### Requirement: CTR-002 `autodo run` starts the instance
`autodo run` SHALL check the storage (CTR-003), prepare TLS (CTR-004) and the setup token (CTR-008), and then, in one process, serve the app and its API over HTTPS on port 8443 on every container interface and run the scheduler (CTR-006). It SHALL log to standard output, including the URL `https://localhost:8443/` and the SHA-256 fingerprint of the instance CA. On `SIGTERM` it SHALL stop within 10 seconds and exit 0.

#### Scenario: CTR-002.a Start-up
- **GIVEN** a valid `/state` mount
- **WHEN** `autodo run` starts
- **THEN** the log SHALL show the URL and the CA fingerprint, an HTTPS client asking for `/` on port 8443 SHALL be sent to `/setup`, and the scheduler SHALL be running

#### Scenario: CTR-002.b Clean shutdown
- **WHEN** the running instance receives `SIGTERM`
- **THEN** it SHALL stop accepting connections, stop the scheduler as in CTR-006.c, and exit 0 within 10 seconds

### Requirement: CTR-003 Storage checks at start
Before doing anything else, `autodo run` SHALL refuse to start, exit non-zero and write nothing when `/state` is not a separate mount, when the app user cannot create and remove a file in it, or when `/state` lies inside a git worktree (a `.git` entry in it or in any parent directory visible to the container). The error SHALL name the path, the reason and how to fix the run command.

#### Scenario: CTR-003.a `/state` is not a mount
- **WHEN** `autodo run` starts and `/state` is part of the container's own filesystem rather than a mount
- **THEN** it SHALL exit non-zero, say that `/state` must be a named volume, show the `-v` option to add, and create nothing

#### Scenario: CTR-003.b `/state` is not writable
- **WHEN** `/state` is mounted but the app user cannot write to it
- **THEN** it SHALL exit non-zero, naming the uid it runs as and the owner of `/state`

#### Scenario: CTR-003.c Data inside a git worktree
- **WHEN** `/state` contains a `.git` entry, or a parent directory visible in the container does
- **THEN** it SHALL exit non-zero, naming the path and the worktree, and create nothing

#### Scenario: CTR-003.d Valid storage
- **WHEN** `/state` is a writable mount outside any worktree, whether or not a leftover `/backup` or `/shared` is mounted
- **THEN** the start-up SHALL continue, and nothing SHALL be read from or written to `/backup` or `/shared`

### Requirement: CTR-004 The instance's own certificate authority
On start, `autodo run` SHALL make sure `/state/tls` holds a CA, kept as in CTR-010, and a server certificate signed by it for `localhost`, `127.0.0.1`, `::1` and every name in `computer.hostnames` (SET-011), valid for at most 397 days and reissued when under 30 days remain or the names change. Private keys SHALL be owner-readable only and never served. The `/tls` page, served without login, SHALL show the CA fingerprint, trust instructions per OS, and the CA as PEM and DER.

#### Scenario: CTR-004.a First start creates the CA and certificate
- **GIVEN** an empty `/state`
- **WHEN** `autodo run` starts, and later restarts after `computer.hostnames` was set to `autodo.home.arpa` and `192.168.1.20`
- **THEN** `/state/tls` SHALL hold a CA certificate and key and a server certificate and key, the first server certificate SHALL name the three defaults, the one after the restart SHALL be signed by the same CA and also name both host names, both key files SHALL be readable by the owner only, and the instance SHALL serve the current certificate

#### Scenario: CTR-004.b Restart keeps the CA and renews when needed
- **GIVEN** an existing CA and server certificate
- **WHEN** the instance restarts with unchanged names and more than 30 days left, and again after the names change to other local names, and again with fewer than 30 days left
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

### Requirement: CTR-006 In-process scheduler
While `autodo run` runs, it SHALL start each job once its interval has passed since that job's latest run started: `sync` per STO-027 while cloud storage is connected, `mail-sweep` per MIN-002, `inbox-sweep` 15 minutes. It SHALL start no job while the vault is locked or the instance does not hold the write lease (STO-003). Overdue or never-run jobs SHALL start once, soon after the first unlock. Runs follow JOB-001 and JOB-002. Shutdown SHALL interrupt a running job.

#### Scenario: CTR-006.a Jobs run on schedule
- **GIVEN** an unlocked instance with cloud storage connected whose clock is advanced in steps
- **WHEN** 60 minutes pass after the latest `sync` run started
- **THEN** `sync` SHALL start once, and its run SHALL be recorded with actor `job:<name>` as in JOB-001

#### Scenario: CTR-006.b Catch-up after a stop
- **GIVEN** cloud storage is connected and the latest `sync` run started 3 days ago
- **WHEN** the instance starts and a user logs in
- **THEN** `sync` SHALL start once within 2 minutes of the login

#### Scenario: CTR-006.c Shutdown interrupts a running job
- **GIVEN** a `sync` run is in progress
- **WHEN** the instance receives `SIGTERM`
- **THEN** no other job SHALL start, the sync SHALL be stopped without publishing a partial generation, its run SHALL be recorded as `failed` with `interrupted by shutdown`, and the process SHALL exit within 10 seconds

#### Scenario: CTR-006.d No secret store in the container
- **WHEN** the scheduler starts `sync` on an unlocked instance with Proton Drive connected
- **THEN** the driver SHALL get its session from the vault (STO-014), and no other secret store SHALL be consulted

#### Scenario: CTR-006.e Nothing runs while locked
- **GIVEN** an instance with cloud storage connected that has restarted and where nobody has logged in, with `sync` overdue
- **WHEN** 26 hours pass
- **THEN** no job SHALL start, no cloud storage call SHALL be made, and nothing SHALL be written to the database or the storage backend

#### Scenario: CTR-006.f The mail sweep runs every 15 minutes
- **GIVEN** an unlocked instance with a mail connection and the default sweep interval, whose clock is advanced in steps
- **WHEN** 15 minutes pass after the latest `mail-sweep` run started
- **THEN** `mail-sweep` SHALL start once, and SHALL NOT start again before another 15 minutes have passed

#### Scenario: CTR-006.g The inbox sweep runs every 15 minutes
- **GIVEN** an unlocked instance with Proton Drive connected and a default inbox scope, whose clock is advanced in steps
- **WHEN** 15 minutes pass after the latest `inbox-sweep` run started
- **THEN** `inbox-sweep` SHALL start once, and SHALL NOT start again before another 15 minutes have passed

### Requirement: CTR-007 Health probe
`GET /healthz` SHALL need no session and SHALL return only a status: `200` with `{"status": "ok"}` while the server answers and the scheduler is alive, and `503` with `{"status": "unhealthy"}` otherwise. `autodo healthcheck` SHALL request it on `https://127.0.0.1:8443/`, trusting only the instance CA, and SHALL exit 0 on `200` and 1 on anything else or after 5 seconds.

#### Scenario: CTR-007.a Healthy
- **WHEN** a client without a session requests `/healthz` on a running instance
- **THEN** the response SHALL be `200` with exactly `{"status": "ok"}`, and SHALL carry the security headers of WEB-003

#### Scenario: CTR-007.b Scheduler stopped
- **WHEN** the scheduler has stopped while the server still runs
- **THEN** `/healthz` SHALL return `503` with exactly `{"status": "unhealthy"}`

#### Scenario: CTR-007.c Healthcheck command
- **WHEN** `autodo healthcheck` runs against a healthy instance, an unhealthy one, an unreachable port, and a server whose certificate is not from the instance CA
- **THEN** it SHALL exit 0 for the first and 1 for the other three, each within 5 seconds

### Requirement: CTR-008 First-run setup token
While the instance has no vault, each start of `autodo run` SHALL print a new random setup token of at least 128 bits to the log and keep only its hash. Every page but `/setup`, `/tls`, `/healthz` and the built files SHALL go to `/setup`, and the API SHALL refuse all but setting up. A valid token SHALL open setting up (CFG-020); repeated wrong ones SHALL lock it for a while. Once the vault exists, no token SHALL be printed and `/setup` SHALL answer `404`.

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

### Requirement: CTR-009 Production image contract
The `runtime` stage of the `Containerfile` SHALL build on the digest-pinned base, run `tini` as PID 1 and the non-root uid 10001, expose only port 8443, set `AUTODO_DATA_DIR=/state`, run `autodo run`, declare a `HEALTHCHECK` with `autodo healthcheck` and no `VOLUME`. It SHALL include the Proton Drive CLI at a pinned, checksum-verified version, and SHALL contain no restic, no development tools, no secret store and no secret in its environment or build arguments.

#### Scenario: CTR-009.a Runtime stage contract
- **WHEN** the image contract check inspects the `runtime` stage
- **THEN** it SHALL pass only if the base is pinned by digest, the entrypoint is `tini`, the user is uid 10001, the only exposed port is 8443, `AUTODO_DATA_DIR` is `/state`, the command is `autodo run`, a `HEALTHCHECK` runs `autodo healthcheck`, and no `VOLUME` is declared, and it SHALL name each rule that is broken

#### Scenario: CTR-009.b The Proton Drive CLI is pinned and verified
- **WHEN** the `runtime` stage installs the Proton Drive CLI
- **THEN** the download SHALL name an exact version, the build SHALL fail when the file's SHA-256 does not match the checksum written in the `Containerfile`, and the stage SHALL not install restic

#### Scenario: CTR-009.c No development tools or secrets
- **WHEN** the image contract check inspects the `runtime` stage
- **THEN** it SHALL fail when the stage installs or copies in uv, Node, git, a compiler, `pass` or GnuPG, or sets an `ENV` or `ARG` whose name contains `PASSWORD`, `SECRET`, `TOKEN` or `KEY`, naming the line

### Requirement: CTR-010 The certificate authority signs only local names
The CA SHALL carry a critical name constraint that permits only `localhost`, names under `local`, `lan`, `home.arpa`, `internal` and `ts.net`, the address ranges of WEB-002, and the names in `computer.hostnames` when the CA is made. The CA SHALL be kept while it permits every wanted name; when one is not permitted, the start SHALL make a new CA that permits it and log that devices must trust it again. The `/tls` page SHALL say that the CA vouches only for local names.

#### Scenario: CTR-010.a A leaked CA key signs only local names
- **GIVEN** a CA made while `computer.hostnames` held `autodo.example.com`
- **WHEN** someone with the CA key signs certificates for `bank.example.org`, `203.0.113.7` and `nas.example.com`, and a client that trusts the CA checks them and the instance's own certificate
- **THEN** the three SHALL fail the check, and the instance's certificate for `localhost`, `autodo.example.com`, `laptop.local`, `192.168.1.20` and `fd12::1` SHALL pass

#### Scenario: CTR-010.b A name outside the CA makes a new CA
- **GIVEN** a CA made with no host names
- **WHEN** the instance restarts after `computer.hostnames` was set to `laptop.local`, and again after it was set to `autodo.example.com`
- **THEN** the first restart SHALL keep the CA, and the second SHALL make a new CA that permits `autodo.example.com`, sign the server certificate with it, and log that devices must trust the new CA again

### Requirement: CTR-011 A task on the host asks whether to update
`autodo update-wanted` SHALL exit 0 when a user asked for an update (REL-026) and 1 when not, print no version and no command, and store when it was asked. `autodo update-wanted --went-back <version>` SHALL store that this version did not start, after which no update is wanted. Both SHALL work while the vault is locked, and SHALL store nothing about the users or their data outside the vault.

#### Scenario: CTR-011.a Asked while locked
- **GIVEN** `alex` asked for an update, and the instance restarted and is locked
- **WHEN** `autodo update-wanted` runs in the container
- **THEN** it SHALL exit 0 with no version in its output, and the time SHALL be stored

#### Scenario: CTR-011.b Nothing asked
- **GIVEN** no user asked for an update
- **WHEN** `autodo update-wanted` runs
- **THEN** it SHALL exit 1

#### Scenario: CTR-011.c Went back
- **GIVEN** an update is wanted
- **WHEN** `autodo update-wanted --went-back 1.2.0` runs, and then `autodo update-wanted`
- **THEN** the second SHALL exit 1, and `1.2.0` SHALL be known as the version that did not start
