## Why

Step 5b (#34) ships autodo 1.0 to people who don't have a checkout. They need one place to read what autodo is,
copy the install command, see what changed, and let the launcher find the current release. ADR 0013 §7 chose a
small static site at `autodo.now`, rendered from the repository and hosted on GitHub Pages.

## What Changes

- New `site/` sources: page templates, one stylesheet, `features.toml` (what each release ships) and the page
  copy. No JavaScript, no web fonts, no images from other hosts.
- New `tools.site`: `build --out <dir>` renders the static site; `preview` serves a build on `127.0.0.1` for
  copy and layout work. Not shipped in the app image.
- Pages: `/` (pitch, features in the current stable release, "coming next", install snippet, how it works in
  three steps), `/install` (Linux and WSL2, upgrade, uninstall, verifying the image signature and the script
  checksum), `/changelog` (from `CHANGELOG.md`), and a 404 page.
- Files: `install.sh` and the `autodo` launcher (copied from the launcher sources once `host-launcher` lands),
  `releases.json` (per channel: version, image digest, changelog link, launcher checksum), `SHA256SUMS`, `CNAME`
  (`autodo.now`) and `.nojekyll`.
- The build refuses any page that loads a script, a cookie-setting or third-party asset, or lacks the content
  security policy.
- New workflow `.github/workflows/site.yml`: `workflow_dispatch` (copy edits) and `workflow_call` (the release
  workflow calls it after publishing). Builds with `tools.site` and deploys to GitHub Pages.
- `markdown-it-py` joins the dev dependency group to render the changelog (ADR 0013 §7 names "a Markdown
  renderer"; it is not in the runtime image).

Interface with `release-pipeline` (built in parallel). The site only *reads* what that change produces:
`CHANGELOG.md`, one release record per published release, and the call into `site.yml`. The formats are in
`design.md` §2, agreed with PR #66: #66 uploads a `release.json` asset to each GitHub Release and lets its
self-check accept a `site` job. This change adds that one job to `release.yml` (it can't exist before
`site.yml` does) and edits no other release pipeline file.

## Capabilities

### New Capabilities

- `site/website` (WWW): the static project website, its build, its checks and its deploy.

### Modified Capabilities

None.

## Constitution check

- **P1**: the site distributes releases only. It holds no user data, and the app never calls it. This change adds
  **no app egress and no new outbound host for the app**. The site's deploy workflow talks to the GitHub API from
  CI (Pages deploy, reading release records), which is CI, not the app.
- **P2**: the site and its sources hold product copy and release metadata only; the guardrail lint and gitleaks
  cover `site/` like the rest of the repo. ADR 0014: product copy stays generic.
- **P9**: every scenario below has a tagged test.
- **P12**: Jinja2 is already in the stack; `markdown-it-py` is a dev-only tool dependency, not app stack.
- **P14**: the site serves the launcher but does not change what it may do (that is `host-launcher`).
- **GRD-009**: `site.yml` uses no `secrets.`, pins third-party actions by SHA and never triggers on
  `pull_request_target`.

Violates none.

## Scenario IDs

All added (new capability):

| Requirement | Scenarios |
|---|---|
| WWW-001 Site build | WWW-001.a, WWW-001.b |
| WWW-002 Home page | WWW-002.a, WWW-002.b, WWW-002.c |
| WWW-003 Install page | WWW-003.a, WWW-003.b |
| WWW-004 Changelog page | WWW-004.a, WWW-004.b, WWW-004.c |
| WWW-005 `releases.json` | WWW-005.a, WWW-005.b, WWW-005.c |
| WWW-006 Downloads and checksums | WWW-006.a, WWW-006.b |
| WWW-007 No trackers or third-party assets | WWW-007.a, WWW-007.b |
| WWW-008 Readable without help | WWW-008.a |
| WWW-009 Deploy workflow | WWW-009.a, WWW-009.b |

Modified: none. Removed: none.

## Impact

- New: `site/`, `tools/site/`, `.github/workflows/site.yml`, a `site` job in `release.yml`, tests under `tests/devtools/site/`,
  `changelog.d/website.md`.
- `pyproject.toml`: `markdown-it-py` in the dev group; `uv.lock`.
- `docs/capabilities.md`: `site/website` becomes living on archive.
- Maintainer, outside the repo: DNS for the `autodo.now` apex (GitHub Pages A/AAAA records) and Pages enabled
  with the "GitHub Actions" source.
