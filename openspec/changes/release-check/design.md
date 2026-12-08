# Design: release-check

## Context

ADR 0013 kept update checks on the host: the launcher reads `https://autodo.now/releases.json` when a user runs
`autodo upgrade --check`, and P1 says the app never calls autodo.now. Issue #37 offered three ways to tell users
inside the app; the owner chose B, a check by the app itself (Q6), on by default with a first-run prompt (Q63 B)
and with a channel picker that defaults to the running version's channel (Q64 B).

## Decisions

### 1. Amend P1 narrowly, not "updates are allowed"
P1 v1.7 reads (second paragraph):

> The project website (autodo.now) and the image registry only distribute releases. They are not a hosted
> backend: they hold no user data. The app makes no telemetry calls. Its one call to autodo.now is a release
> check. It is on by default, but sends nothing until a user has accepted it on first run, and any user can
> turn it off. It fetches only the public list of newest releases, sends nothing about the instance, its users
> or its data, and downloads and installs nothing. Upgrading stays with the host launcher (P14), which looks
> for updates when a user runs it.

"On by default with a prompt" (Q63 B) still keeps the rule that every external host is one a user chose: the
default is only what the prompt preselects, and no byte leaves before someone answers it.

### 1a. The first-run prompt is a setup wizard step (Q65)
The owner chose the wizard over Home: during the alpha every user goes through setup, so there is no separate
prompt for upgraded instances. The step comes after cloud storage, before Home (CFG-001 now has six steps).
An instance whose setup recorded no answer (an older dev instance, or a wizard closed on that step) sends
nothing; a user can turn the check on from the Updates page.

### 2. Treat it like a connection, without being a configurable one
The release check is a built-in setting (on, off, or unanswered) rather than a connection a user adds with a URL: the host is
fixed, there are no credentials and nothing to bind. It still *declares* `autodo.now` the way a connection
does, and the connections page lists it while it is on, so "every external host is one a user chose" (CON-002)
stays true and visible in one place.

### 3. Reuse `releases.json`, send nothing
WWW-005 already publishes the newest version per channel for the launcher. The app fetches the same static
file, so the site needs no change and serves no per-instance answer. The request has no version in the path,
query or `User-Agent`: GitHub Pages logs (which we don't control) see an IP address and a constant UA, the
same as any browser fetching the file. The channel (REL-021) is applied locally to the full file, which keeps that choice off the wire.

### 4. Ports and adapters
- `ports/releases.py`: `ReleaseFeed` protocol, `latest() -> dict[str, str]` (channel → version) or raises
  `ReleaseFeedError`.
- `adapters/net/release_feed.py`: `AutodoNowFeed`, an `httpx2` client (already a runtime dependency, as in `adapters/llm/http.py`) with a transport
  that runs every request through `Allowlist({"autodo.now"})` from `adapters/net/egress.py`,
  `follow_redirects=False`, timeout 10 s, streaming read capped at 64 KiB, fixed headers.
- `core/release.py`: pure `newer_release(running: Version, feed: Mapping[str, str]) -> Version | None`,
  using the existing `Version` ordering. Core imports no adapter.
- State: a small `release_check` row (state unanswered/`on`/`off`, channel or none, checked_at, outcome,
  reason, available version) and a per-user
  `release_notice_dismissed` version, in the instance database with an Alembic migration. Turning the check
  off clears the row's result.
- Scheduling: the `release-check` job is registered with the existing scheduler (JOB-001) and is a no-op
  (no request) while off or on `0.0.0`. Start-up runs it once in the background, so a slow or offline network
  never delays start.

### 5. UI
A new *Updates* page under Settings › This computer: the switch with its explanation (UIX-004), the channel
picker (`stable`/`next`, defaulting to the running version's), the running version, the last check (time, outcome, reason) and Check now. The setup wizard gets the updates step (REL-017) at `/welcome/updates`, after
`/welcome/cloud`. Home gets the notice panel (REL-020) next to the What's new panel (REL-008), using the existing dismissible panel pattern. The connections page gets a read-only row
"Release check · autodo.now" while it is on.

## What leaves the machine
Only once a user has kept the check on in setup (or turned it on later), and while it stays on: one `GET https://autodo.now/releases.json` per start, per day and per Check now,
through `AutodoNowFeed`. No version, identifier, cookie or user data.

## Risks
- **The site is down or moved**: the check fails visibly and keeps the earlier result; nothing else depends on it.
- **A wrong `releases.json`**: a malformed or unknown version is a failed check (REL-019.d), never a crash and
  never a notice for a version that doesn't parse.
- **IP visibility to GitHub Pages**: inherent to any fetch; stated in the setup step and on the Updates page,
  and the reason nothing is sent before it is answered.
- **Channel picker vs. the launcher's channel**: the app can't see the launcher's settings file, so a user can
  pick `next` in the app while the launcher installs `stable`. The notice then says a candidate exists, but
  `autodo upgrade` follows the launcher's channel. The Updates page says so and links to the install page,
  which explains `autodo install --channel next`.

## Alternatives
- **A: the launcher passes the latest version in at start** (no app egress). Rejected by the owner; it would
  also go stale on instances that run for months without a restart.
- **Query the GitHub Releases API**: a second, third-party host with rate limits and richer request logs.
  `releases.json` on autodo.now is already the launcher's source of truth.
