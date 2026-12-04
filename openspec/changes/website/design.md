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

### 2. Contract with `release-pipeline`

The site reads three things the release pipeline produces and writes none of them.

**a. `CHANGELOG.md`** at the repo root, compiled from `changelog.d/` fragments at release time:

```markdown
## 1.0.0 (2026-12-20)
### New
- You can now …
### Fixed
- …
```

Each `## <version> (<YYYY-MM-DD>)` heading starts a release. `###` headings are the fragment types (New, Better,
Fixed, Heads-up). Versions with a pre-release part (`1.0.0-rc.2`) are shown with a "preview" badge. The page
anchor for a version is `v<version>`, for example `/changelog/#v1.0.0`. `releases.json` links to the same anchor.
Fragments still in `changelog.d/` are unreleased and never appear on the site. A missing `CHANGELOG.md` renders
the page with "No releases yet."

**b. Release records**: one JSON file per published release, uploaded by the tag workflow as the GitHub Release
asset `release.json`:

```json
{
  "version": "1.0.0",
  "channel": "stable",
  "image": "ghcr.io/hongaar/autodo",
  "digest": "sha256:<64 hex>",
  "launcher_sha256": "<64 hex>",
  "published": "2026-12-20"
}
```

`site.yml` downloads the `release.json` of every non-draft release into a directory and passes it as
`--releases`. Locally and in tests, `--releases` points at a directory of synthetic records; with no directory
the site builds as "before the first release". `releases.json` takes, per channel, the record with the highest
SemVer. `stable` accepts only versions without a pre-release part; `next` accepts only versions with one, and
when no `next` record is newer than the newest `stable` one, `next` points at stable (a user on `next` always
gets the newest build).

**c. The deploy hook**: the tag workflow, after the GitHub Release exists, calls
`uses: ./.github/workflows/site.yml` with no inputs. `site.yml` is owned by this change.

If `release-pipeline` lands with different formats, the change that lands second adapts; the formats live in one
module (`tools/site/inputs.py`) so the adaptation is local.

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
- job refuses to deploy unless `github.ref` is `refs/heads/main` or a `refs/tags/v*` tag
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
