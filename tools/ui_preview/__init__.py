"""See the web UI while changing it: a preview server and screenshots (specs DEV-004, DEV-005).

``scripts/ui preview`` serves the synthetic page inventory of the UI tests from a temporary
folder on 127.0.0.1, restarts on source changes and keeps the stylesheet built.
``scripts/ui shots [page ...] [--light|--dark] [--desktop|--phone]`` takes screenshots.

Only synthetic data (``tests/fixtures/ui_pages.py``) is used; no state path is taken from the
environment, so the data dir and secret stores are never read (constitution P2).
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Generator, Sequence
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HOST = "127.0.0.1"
PORT = 8765
SOURCE = Path("src")
STATIC = SOURCE / "autodo/adapters/web/static"
WATCHED = (".py", ".html")
SCHEMES = ("light", "dark")
SIZES = ("desktop", "phone")
SHOTS_DIR = Path(".ui-shots")


# ── the server ────────────────────────────────────────────────────────────────
@contextmanager
def preview_server(root: Path, port: int = PORT) -> Generator[tuple[Any, str, str]]:
    """A server for the seeded synthetic site under ``root``: (server, url, user name)."""
    from autodo.adapters.web.app import create_web_app
    from autodo.adapters.web.server import build_server
    from tests.fixtures.ui_pages import seeded_site

    site, _ = seeded_site(root)
    files = site.tls.files
    app = create_web_app(site.context())
    server = build_server(app, HOST, port, files.server_cert, files.server_key, quiet=True)
    try:
        yield server, f"https://{HOST}:{port}", "alex"
    finally:
        site.instance.close()


def serve(port: int) -> None:
    from tests.fixtures.instance import PASSWORD

    with (
        tempfile.TemporaryDirectory(prefix="autodo-preview-") as tmp,
        preview_server(Path(tmp), port) as (server, url, user),
    ):
        print(f"preview: {url}/  (log in as {user} / {PASSWORD}; synthetic data)", flush=True)
        with suppress(KeyboardInterrupt):
            server.run()


# ── watching ──────────────────────────────────────────────────────────────────
def css_watch_command(root: Path) -> list[str]:
    """The Tailwind CLI in watch mode, writing the stylesheet the app serves."""
    from tools.ui_build import CSS_IN
    from tools.ui_build import STATIC as OUT

    return [
        *("npx", "--no-install", "@tailwindcss/cli"),
        *("-i", str(root / CSS_IN), "-o", str(root / OUT / "app.css"), "--minify", "--watch"),
    ]


def restarts_on(path: str | Path) -> bool:
    """A change to this file restarts the server: Python and templates, not built assets."""
    p = Path(path)
    return p.suffix in WATCHED and STATIC.as_posix() not in p.as_posix()


def watch(port: int) -> int:
    import watchfiles

    from tools.ui_build import ensure_node_modules

    root = Path.cwd()
    ensure_node_modules(root)
    css = subprocess.Popen(css_watch_command(root), cwd=root)
    try:
        watchfiles.run_process(
            root / SOURCE,
            target=serve,
            args=(port,),
            watch_filter=lambda _change, path: restarts_on(path),
        )
    except KeyboardInterrupt:
        pass
    finally:
        css.terminate()
        css.wait(timeout=10)
        print("rebuilding the committed assets (tools.ui_build) …", flush=True)
        subprocess.run([sys.executable, "-m", "tools.ui_build"], cwd=root, check=False)
    return 0


# ── screenshots ───────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Shot:
    path: str
    size: str
    scheme: str

    @property
    def file(self) -> str:
        return f"{page_name(self.path)}-{self.size}-{self.scheme}.png"


def page_name(path: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", path.lower()).strip("-") or "home"


def shot_plan(
    paths: Sequence[str],
    pages: Sequence[str] = (),
    schemes: Sequence[str] = SCHEMES,
    sizes: Sequence[str] = SIZES,
) -> list[Shot]:
    """The screenshots to take. A page name matches itself and the pages below it."""

    def wanted(path: str) -> bool:
        name = page_name(path)
        return not pages or any(name == p or name.startswith(f"{p}-") for p in pages)

    return [
        Shot(path, size, scheme)
        for size in sizes
        for scheme in schemes
        for path in paths
        if wanted(path)
    ]


def shots_env(argv: Sequence[str]) -> dict[str, str]:
    """Arguments of ``scripts/ui shots`` as the variables ``tests/e2e/test_ui_shots.py`` reads."""
    parser = argparse.ArgumentParser(prog="scripts/ui shots")
    parser.add_argument("pages", nargs="*", help="page names, for example: home settings scopes")
    parser.add_argument("--light", action="store_const", const="light", dest="scheme")
    parser.add_argument("--dark", action="store_const", const="dark", dest="scheme")
    parser.add_argument("--desktop", action="store_const", const="desktop", dest="size")
    parser.add_argument("--phone", action="store_const", const="phone", dest="size")
    parser.add_argument("--out", default=str(SHOTS_DIR), help=f"folder (default {SHOTS_DIR})")
    args = parser.parse_args(argv)
    return {
        "UI_SHOTS": args.out,
        "UI_SHOTS_PAGES": ",".join(args.pages),
        "UI_SHOTS_SCHEMES": args.scheme or ",".join(SCHEMES),
        "UI_SHOTS_SIZES": args.size or ",".join(SIZES),
    }


def shots(argv: Sequence[str]) -> int:
    env = os.environ | shots_env(argv)
    test = "tests/e2e/test_ui_shots.py"
    argv_ = [sys.executable, "-m", "pytest", "-q", "-s", "-p", "no:randomly", test]
    return subprocess.run(argv_, env=env, check=False).returncode


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    command = args.pop(0) if args else "preview"
    if command == "preview":
        parser = argparse.ArgumentParser(prog="scripts/ui preview")
        parser.add_argument("--port", type=int, default=PORT)
        parser.add_argument("--no-watch", action="store_true", help="serve without reloading")
        opts = parser.parse_args(args)
        if opts.no_watch:
            serve(opts.port)
            return 0
        return watch(opts.port)
    if command == "shots":
        return shots(args)
    print(f"unknown command {command!r}: use preview or shots", file=sys.stderr)
    return 2
