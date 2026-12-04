## Context

ADR 0013 §7 fixes the shape: `site/` in the repo, rendered to static HTML by `tools.site` (Jinja2 plus a
Markdown renderer), pages `/`, `/install`, `/changelog`, files `install.sh`, `releases.json`, `SHA256SUMS`,
GitHub Pages on the `autodo.now` apex, no trackers, cookies, third-party fonts or scripts, deployed by the release
workflow and by manual dispatch. This design fills in the parts the ADR leaves open, chiefly the contract with
`release-pipeline` and `host-launcher`, which are built in parallel.

No ports or adapters are involved: this is project tooling under `tools/`, like `spec_trace` and `gate`, and
nothing under `src/autodo` changes. No data leaves any user's machine. The app never calls the site (P1).

## Decisions

### 1. Sources and output

```
site/
  templates/        base.html, index.html, install.html, changelog.html, 404.html
  static/site.css   one stylesheet, system font stack, light and dark from prefers-color-scheme
  features.toml     the feature list (below)
  copy.toml         pitch, how-it-works steps, install page prose
```

`uv run python -m tools.site build --out _site [--releases <dir>] [--changelog CHANGELOG.md]` writes:

```
_site/index.html  install/index.html  changelog/index.html  404.html
_site/site.css    releases.json  SHA256SUMS  CNAME  .nojekyll
_site/install.sh  _site/autodo          (only when the launcher sources exist, §4)
```

The build is a pure function of its inputs: no clock, no network, sorted keys, fixed line endings, so the same
inputs give byte-identical output (WWW-001.b). The build date is not printed anywhere; each release's date comes
from the changelog.

`tools.site preview [--port 8800]` builds into a temp dir and serves it on `127.0.0.1` only, for copy and layout
iteration. It is tooling, with no scenario.

### 2. Contract with `release-pipeline` (PR #66)

The site reads three things the release pipeline produces and writes none of them. Checked against the
`release-pipeline` proposal (REL-002, REL-004, REL-005, design D1 to D3).

**a. `CHANGELOG.md`** at the repo root, written by `tools.release prepare` (REL-004):

```markdown
## 1.1.0-rc.1 (2026-12-18)
### New
- You can now …
## 1.0.0 (2026-12-10)
### Fixed
- …
```

Each `## <version> (<YYYY-MM-DD>)` heading starts a release, `rc` included (agreed in #66). A heading without a
date still renders, without one. `###` headings are New, Better, Fixed and Heads-up, in that order. `rc` sections exist only above the
newest stable one, because a stable release replaces its `X.Y.Z-rc.*` sections (REL-004.a); they get a
"preview" label. The anchor for a version is `v<version>`, for example `/changelog/#v1.0.0`, and
`releases.json` links to it. Fragments in `changelog.d/` (front matter `type`, REL-003) are never read by the
site: text reaches it only through `CHANGELOG.md`. An `rc` keeps its fragments (REL-004.b), but their text is
then also in the `rc` section, which is released. An empty or missing `CHANGELOG.md` renders "No releases yet."

**b. Release records**: one JSON file per published release, uploaded by `release.yml`'s `publish` job as the
GitHub Release asset `release.json`. Agreed with #66: `publish` uploads it, and the upgrade test also reads the previous
release's digest from it (D4).

```json
{
  "version": "1.0.0",
  "channel": "stable",
  "image": "ghcr.io/hongaar/autodo",
  "digest": "sha256:<64 hex>",
  "launcher_sha256": null,
  "published": "2026-12-10"
}
```

`launcher_sha256` is `null` until `host-launcher` lands, then the SHA-256 of the `autodo` script that release
shipped. `site.yml` downloads the `release.json` of every published release into a directory and passes it as
`--releases`. Locally and in tests, `--releases` points at synthetic records; with none, the site builds as
"before the first release". Per channel, `releases.json` takes the record with the highest SemVer (REL-002
ordering). `stable` takes only versions without a pre-release part. `next` takes the newest of the `next` and
`stable` records, so a user on `next` always gets the newest build, even though the `next` image tag stays on
the last `rc`.

**c. The deploy hook**: `release.yml` runs on `push` to `main`, not on a tag (D2), so the site is deployed from
`main`. After `publish`, a `site` job calls `uses: ./.github/workflows/site.yml`. A called workflow gets at most
its caller job's permissions, so that job needs `contents: read`, `pages: write` and `id-token: write`.
REL-005.b accepts a `site` job with exactly those permissions (agreed in #66). This change adds the job to
`release.yml`, because `release.yml` can't refer to `site.yml` before `site.yml` is on `main`. It touches
nothing else in `release.yml`.

The image signature is made on `main`, so the cosign identity the install page prints is
`https://github.com/hongaar/autodo/.github/workflows/release.yml@refs/heads/main` with issuer
`https://token.actions.githubusercontent.com`.

All three formats are read in one module (`tools/site/inputs.py`), so a later change to them stays local.

### 3. Features follow the stable release

`site/features.toml`:

```toml
[[feature]]
title = "Mail triage"
text = "autodo reads your mailbox, sorts what matters, and drafts todos. It never sends anything on its own."
since = "1.0.0"        # or "planned"
```

The home page lists under **Features** every feature whose `since` is at or below the current stable version,
and under **Coming next** the rest. Before the first stable release every feature is "coming next" and the page
says autodo is in preview and points to the `next` channel. This enforces ADR 0013's "names only what the
current stable release ships" by construction, rather than by review.

### 4. Launcher files

`host-launcher` will add `launcher/install.sh` and `launcher/autodo`. The build copies them byte-for-byte when
they exist and lists both in `SHA256SUMS` (`sha256sum -c` format). Until they exist, the site serves neither, the
home page shows no `curl … | sh` snippet, and `/install` shows the manual `docker run` / `podman run` commands
from ADR 0005 instead. `releases.json`'s `launcher_sha256` comes from the release record, not from the build,
so it always describes the launcher that release shipped.

### 5. No third-party anything, checked at build time

Every page carries

```html
<meta http-equiv="Content-Security-Policy"
      content="default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'">
```

(GitHub Pages can't set headers, so the meta tag is the policy.) After rendering, the build parses every HTML
file and fails, naming the page and the URL, on: any `<script>`, any inline `style=` or `on…=` attribute, any
`<link>`, `<img>`, `<source>`, `<iframe>`, `<object>` or `@import`/`url()` that points off-site, or a missing or
weaker CSP. Plain `<a href>` links to other sites (GitHub, the docs) are allowed. Inline SVG icons are allowed.
No cookies is then automatic: a static site with no scripts sets none.

### 6. Readable without help

No JavaScript at all: the install snippet is a `<pre>` the user selects. `lang="en"`, one `<h1>` per page,
`<header>`/`<nav>`/`<main>`/`<footer>` landmarks, a skip link, and a layout that holds at 360 px. Checked
statically on the built HTML, plus `scripts/ui`-style screenshots during copy work (not a gate).

### 7. Deploy

`.github/workflows/site.yml`:

- triggers: `workflow_dispatch` and `workflow_call` only (never `push`, never `pull_request_target`)
- permissions: `contents: read`, `pages: write`, `id-token: write`, nothing else
- the deploy job runs only when `github.ref` is `refs/heads/main` (releases run on `main`, design D2 of
  `release-pipeline`)
- steps: checkout (SHA-pinned), `astral-sh/setup-uv` (SHA-pinned), download release records with
  `gh release download --pattern release.json` using `github.token` (not `secrets.`), `uv run python -m tools.site
  build --out _site --releases <dir>`, `actions/upload-pages-artifact`, `actions/deploy-pages` (SHA-pinned)

A static contract test parses the YAML and checks all of the above (WWW-009). The existing GRD-009 self-check
already covers every workflow for secrets, pinning and `pull_request_target`.

The build itself runs in the normal gate through the tests in `tests/devtools/site/`, so a pull request that
breaks the site fails CI. `tools/gate` is not changed (the release pipeline is editing it).

## Risks / Trade-offs

- **Formats drift between the two parallel changes** → contract in one module, synthetic fixtures for both
  inputs, and a note in the PR for the release-pipeline author.
- **GitHub Pages serves stale `releases.json` for a few minutes after a release** → acceptable: the launcher
  trusts digests from the file and the old digest is still valid.
- **Meta-tag CSP is weaker than a header** (no `frame-ancestors`) → acceptable for a static site with no
  scripts and no forms.
- **Apex domain on Pages needs four A and four AAAA records** → maintainer task on #34, documented on the PR.
