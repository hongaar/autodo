# constitution: a release check against autodo.now

## Why

Today only the host launcher knows that a newer release exists, and only when someone runs `autodo upgrade
--check`. Most users never open a terminal after installing, so they stay on old versions without knowing.
Issue #37 asked how the app could tell them. The owner chose a check that the app makes itself against
`autodo.now` (answer to Q6: B), on by default with a first-run prompt in the setup wizard (Q63: B, Q65) and a channel picker (Q64: B), over the launcher passing the version in at start. The constitution forbids
this today (P1: "the app never calls them … makes no update checks"), so this change amends P1.

## What changes

- **Constitution P1 (v1.6 → v1.7)**: the app MAY make one kind of call to `autodo.now`: a release check. It is
  on by default but sends nothing until a user has accepted it on first run, and any user can turn it off. It
  fetches only the public `releases.json`, sends nothing about the instance, its users or its data, and never
  downloads or installs anything. Upgrading stays the launcher's job (P14).
- **`platform/releases`** gets five requirements:
  - REL-017 the release check is **asked during setup**: a new updates step in the setup wizard (Keep on
    preselected, or Turn off); nothing is sent until a user keeps or turns it on; later changes on a new
    Settings › This computer › *Updates* page; audited; the connections page lists `autodo.now` while on
  - REL-018 exactly **what the check sends**: one `GET https://autodo.now/releases.json`, through the declared-host
    allowlist, no redirects, no cookies, no query string, a fixed `User-Agent: autodo` without a version, a
    size cap and a timeout; nothing while off or unanswered, or on an unreleased `0.0.0` build
  - REL-019 **when it runs and what it keeps**: at start, daily as the `release-check` job, and on *Check now*;
    a failed or malformed answer is recorded and shown, never retried in a loop
  - REL-020 the **notice on Home**: a dismissible "autodo X is available" panel with the changelog link and the
    `autodo upgrade` command; dismissed per user and per version; gone when the check is turned off
  - REL-021 a **channel picker** (`stable` or `next`) on the Updates page, defaulting to the running version's
    channel
- **`platform/settings-ui`**: CFG-001 MODIFIED, the setup wizard gets a sixth step, updates, after cloud storage.
  During the alpha every instance goes through setup, so upgraded instances get no separate prompt (Q65).
- **ADR 0013** gets an amendment line, and the `platform/launcher` purpose line ("the app itself makes no update
  calls") is reworded to match.

## Constitution check

- **P1**: amended by this change (title `constitution: …`, approved by the owner as Q62). The new host
  `autodo.now` is declared by the release check exactly as a connection declares its host, and the same
  allowlist refuses every other host and every redirect. autodo.now stays a static site with no user data;
  the request carries nothing that identifies the instance (no version, no ID, no cookie).
- **P2**: no real data; fixtures use a local fake of `releases.json`.
- **P3**: no money, and no external effect: a read-only `GET`.
- **P5**: no LLM egress.
- **P6**: the HTTP fetch is an adapter behind a port; the version comparison stays in `core/release.py`.
- **P9**: every new scenario gets a tagged test.
- **P14**: the app still never upgrades itself; the notice points at the launcher.
- No other principle is touched, and none is violated.

## New outbound host

**Yes: `autodo.now`** (HTTPS, port 443, path `/releases.json` only), and only once a user has kept the release check
on in the setup wizard (or turned it on later), and while it stays on. No LLM egress.

## Scenario IDs

| ID | Status |
|---|---|
| REL-017.a Asked during setup | new |
| REL-017.b Keep on is audited and declares the host | new |
| REL-017.c Turn off | new |
| REL-017.d Not answered | new |
| REL-018.a Exactly one anonymous request | new |
| REL-018.b Nothing is sent while off | new |
| REL-018.c Other hosts and redirects are refused | new |
| REL-018.d An unreleased build never checks | new |
| REL-019.a A newer stable release is found | new |
| REL-019.b Up to date | new |
| REL-019.c A failed check is shown, not retried | new |
| REL-019.d Check now | new |
| REL-020.a The notice on Home | new |
| REL-020.b Dismissed per user and version | new |
| REL-020.c Turning the check off clears it | new |
| REL-021.a The channel defaults to the running version's | new |
| REL-021.b Picking a channel | new |

| CFG-001.a A fresh instance is set up in the browser | modified: keeps the release check on at the new updates step |

CFG-001's requirement text is modified (six steps). No scenario is removed.
