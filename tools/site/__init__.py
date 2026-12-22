"""The autodo.now website (capability site/website, ADR 0013 §7).

``uv run python -m tools.site build --out _site [--releases DIR] [--changelog CHANGELOG.md]``
renders ``site/`` into a static site for GitHub Pages.
``… preview [--port 8800] [--as stable|preview|none]`` (or ``scripts/site preview``) serves it on
127.0.0.1 and builds it again on every page load, for copy and layout work.

The build is a pure function of its inputs (no network, no clock), validates every input before
writing anything, and refuses pages that load anything from another origin (WWW-007).
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import shutil
import sys
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markdown_it import MarkdownIt

from tools.site.check import CSP, check_css, check_policy, check_structure
from tools.site.docs import (
    APP_SOURCES,
    app_links,
    check_choices,
    check_links,
    load_docs,
    site_links,
)
from tools.site.inputs import (
    InputError,
    Release,
    Section,
    load_changelog,
    load_features,
    load_highlights,
    load_releases,
    newest,
)

DOMAIN = "autodo.now"
SITE_URL = f"https://{DOMAIN}"
INSTALL_CMD = f"curl -fsSL {SITE_URL}/install.sh | sh"
WINDOWS_CMD = f"irm {SITE_URL}/install.ps1 | iex"
REPO = "hongaar/autodo"
IMAGE = f"ghcr.io/{REPO}"
SIGNER = f"https://github.com/{REPO}/.github/workflows/release.yml@refs/heads/main"
ISSUER = "https://token.actions.githubusercontent.com"
PAGES = {
    "index.html": "index.html",
    "changelog/index.html": "changelog.html",
    "404.html": "404.html",
}
LAUNCHER_FILES = ("install.sh", "autodo", "install.ps1", "autodo.ps1")


class BuildError(Exception):
    """The site can't be built; the message says why."""


@dataclass(frozen=True)
class Inputs:
    sources: Path = Path("site")
    changelog: Path | None = Path("CHANGELOG.md")
    releases: Path | None = None
    launcher: Path = Path("launcher")
    extra: dict[str, object] = field(default_factory=dict[str, object])
    #: Folders whose links to ``autodo.now/docs/...`` must name an article and anchor (WWW-012).
    app: tuple[Path, ...] = ()


def _markdown() -> MarkdownIt:
    # No raw HTML and no images: changelog text adds no markup and loads nothing (WWW-004.c, 007).
    return MarkdownIt("commonmark", {"html": False}).disable("image")


def _channel(release: Release | None) -> dict[str, object] | None:
    if release is None:
        return None
    return {
        "version": str(release.version),
        "image": release.image,
        "digest": release.digest,
        "changelog": f"{SITE_URL}/changelog/#v{release.version}",
        "launcher_sha256": release.launcher_sha256,
        "published": release.published,
    }


def _launcher(directory: Path) -> dict[str, bytes]:
    present = [n for n in LAUNCHER_FILES if (directory / n).is_file()]
    if not present:
        return {}
    if len(present) != len(LAUNCHER_FILES):
        raise BuildError(
            f"{directory}: needs all of {', '.join(LAUNCHER_FILES)}, "
            f"found only {', '.join(present)}"
        )
    return {n: (directory / n).read_bytes() for n in LAUNCHER_FILES}


def render(inputs: Inputs) -> dict[str, bytes]:
    """Every output file by its path on the site. Raises BuildError; writes nothing."""
    try:
        releases = load_releases(inputs.releases)
        sections: list[Section] = load_changelog(inputs.changelog)
        features = load_features(inputs.sources / "features.toml")
        highlights = load_highlights(inputs.sources / "features.toml")
        articles = load_docs(inputs.sources / "docs")
    except InputError as exc:
        raise BuildError(str(exc)) from exc
    stable, nxt = newest(releases, "stable"), newest(releases, "next")
    downloads = _launcher(inputs.launcher)
    md = _markdown()

    env = Environment(
        loader=FileSystemLoader(inputs.sources / "templates"),
        autoescape=True,
        undefined=StrictUndefined,
        keep_trailing_newline=True,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    newest_version = nxt.version if nxt else None
    context: dict[str, object] = {
        "csp": CSP,
        "site_url": SITE_URL,
        "install_cmd": INSTALL_CMD,
        "image": IMAGE,
        "repo": REPO,
        "signer": SIGNER,
        "issuer": ISSUER,
        "stable": stable,
        "next": nxt if nxt is not stable else None,
        "launcher": bool(downloads),
        "features": [f for f in features if f.shipped_in(newest_version)],
        "planned": [f for f in features if not f.shipped_in(newest_version)],
        "sections": [(s, md.render(s.body)) for s in sections],
        "windows_cmd": WINDOWS_CMD,
        "articles": articles,
        "highlight": (
            md.renderInline(highlights.get(str(sections[0].version)) or sections[0].highlight or "")
            if sections
            else ""
        ),
        **inputs.extra,
    }
    files: dict[str, bytes] = {}
    for out, template in PAGES.items():
        html = env.get_template(template).render(context, page=out)
        files[out] = html.encode()
    if articles:
        files["docs/index.html"] = (
            env.get_template("docs.html").render(context, page="docs/index.html").encode()
        )
    for article in articles:
        html = env.get_template("article.html").render(context, page=article.path, article=article)
        files[article.path] = html.encode()

    static = inputs.sources / "static"
    for path in sorted(p for p in static.rglob("*") if p.is_file()):
        files[path.relative_to(static).as_posix()] = path.read_bytes()
    css = files["site.css"].decode()
    files |= downloads
    manifest = {"channels": {"stable": _channel(stable), "next": _channel(nxt)}}
    files["releases.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    sums = sorted([*downloads, "releases.json"])
    files["SHA256SUMS"] = "".join(
        f"{hashlib.sha256(files[n]).hexdigest()}  {n}\n" for n in sums
    ).encode()
    files["CNAME"] = f"{DOMAIN}\n".encode()
    files[".nojekyll"] = b""

    problems = check_css("site.css", css) + check_choices(articles, css)
    for page in sorted(n for n in files if n.endswith(".html")):
        html = files[page].decode()
        problems += check_policy(page, html) + check_structure(page, html)
    problems += check_links(files, site_links(files) + app_links(inputs.app))
    if problems:
        raise BuildError("the site breaks its own rules:\n  " + "\n  ".join(problems))
    return files


def write(out: Path, files: dict[str, bytes]) -> None:
    """Replace ``out`` with ``files``. Only an empty folder or an earlier build is ever cleared."""
    if out.exists():
        if any(out.iterdir()) and not (out / "CNAME").is_file():
            raise BuildError(
                f"{out}: not empty and not an earlier site build; refusing to clear it"
            )
        shutil.rmtree(out)
    for name, data in sorted(files.items()):
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    if "autodo" in files:
        (out / "autodo").chmod(0o755)


def build(out: Path, inputs: Inputs) -> None:
    write(out, render(inputs))


def sample_releases(sections: list[Section], state: str, folder: Path) -> Path | None:
    """Made-up release records for a preview of the site in one release state.

    ``stable``: the newest changelog version that has no pre-release part (or 1.0.0) is stable.
    ``preview``: the newest changelog version is the only release, on ``next``.
    ``none``: no release.
    Digests are derived from the version: obviously not real.
    """
    if state == "none":
        return None
    if state == "stable":
        stable = [s.version for s in sections if not s.version.prerelease]
        version, channel = (str(stable[0]) if stable else "1.0.0"), "stable"
    else:
        version, channel = (str(sections[0].version) if sections else "1.0.0-rc.1"), "next"
    seed = hashlib.sha256(f"preview:{version}".encode()).hexdigest()
    record = {
        "version": version,
        "channel": channel,
        "image": IMAGE,
        "digest": f"sha256:{seed}",
        "launcher_sha256": None,
        "published": "2026-01-01",
    }
    (folder / f"v{version}").mkdir(parents=True, exist_ok=True)
    (folder / f"v{version}" / "release.json").write_text(json.dumps(record), encoding="utf-8")
    return folder


def preview(port: int, inputs: Inputs, state: str | None = None) -> None:
    """Serve the site on 127.0.0.1 and build it again on every page load, so edits under
    ``site/`` show on a refresh. ``state`` (stable, preview, none) fakes the release records."""
    import functools
    import http.server

    with tempfile.TemporaryDirectory(prefix="autodo-site-") as tmp:
        out = Path(tmp) / "site"
        if state is not None:
            try:
                sections = load_changelog(inputs.changelog)
            except InputError as exc:
                raise BuildError(str(exc)) from exc
            records = sample_releases(sections, state, Path(tmp) / "records")
            inputs = Inputs(
                inputs.sources, inputs.changelog, records, inputs.launcher, app=inputs.app
            )
        build(out, inputs)

        class Handler(http.server.SimpleHTTPRequestHandler):
            def do_GET(self) -> None:
                path = self.path.split("?")[0]
                if path.endswith("/") or path.endswith(".html"):
                    try:
                        build(out, inputs)
                    except BuildError as exc:
                        self.send_error(500, explain=str(exc))
                        return
                super().do_GET()

            def log_message(self, format: str, *args: object) -> None:
                pass

        handler = functools.partial(Handler, directory=str(out))
        with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
            print(f"site preview: http://127.0.0.1:{port}/  (Ctrl-C to stop)", flush=True)
            with contextlib.suppress(KeyboardInterrupt):
                server.serve_forever()


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.site", description=__doc__.splitlines()[0] if __doc__ else None
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("build", "preview"):
        p = sub.add_parser(name)
        if name == "build":
            p.add_argument("--out", type=Path, required=True)
        else:
            p.add_argument("--port", type=int, default=8800)
            p.add_argument(
                "--as",
                dest="state",
                choices=("stable", "preview", "none"),
                help="show the site as with a stable release, only a preview, or no release",
            )
        p.add_argument(
            "--releases", type=Path, help="folder of release.json records (default: none)"
        )
        p.add_argument("--changelog", type=Path, default=Path("CHANGELOG.md"))
        p.add_argument("--sources", type=Path, default=Path("site"))
        p.add_argument("--launcher", type=Path, default=Path("launcher"))
        p.add_argument(
            "--app",
            type=Path,
            nargs="*",
            default=[p for p in APP_SOURCES if p.is_dir()],
            help="folders whose links to autodo.now/docs are checked (default: the app's)",
        )
    args = parser.parse_args(argv)
    inputs = Inputs(args.sources, args.changelog, args.releases, args.launcher, app=tuple(args.app))
    try:
        if args.command == "build":
            build(args.out, inputs)
            print(f"site: built into {args.out}")
        else:
            preview(args.port, inputs, args.state)
    except BuildError as exc:
        print(f"site: {exc}", file=sys.stderr)
        return 1
    return 0
