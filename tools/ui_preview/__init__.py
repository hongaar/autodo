"""See the app while changing it: a preview and screenshots (specs DEV-004, DEV-005).

``scripts/ui preview`` seeds the synthetic world (DEV-006) into a fresh temporary state folder,
serves autodo with it on 127.0.0.1, and runs the frontend's dev server against it, so changes under
``frontend/src/`` show without a build. ``scripts/ui shots [screen ...] [--light|--dark]
[--desktop|--phone]`` takes full-page screenshots of the built app with the same world.

No state path is taken from the environment, so the data dir and secret stores are never read
(constitution P2).
"""

from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Generator, Sequence
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HOST = "127.0.0.1"
PORT = 8765
DEV_PORT = 5173
FRONTEND = Path("frontend")
SCREENS = {
    "today": "/",
    "calendar": "/calendar",
    "mail": "/mail",
    "papers": "/papers",
    "money": "/money",
    "find": "/find",
    "settings": "/settings",
    "office": "/office",
    "receipt": "/receipt",
    "logbook": "/office/logbook",
    "connections": "/office/connections",
    "installation": "/office/installation",
    "profile": "/profile",
    "gallery": "/gallery",
}
SCHEMES = ("light", "dark")
SIZES = {"desktop": {"width": 1280, "height": 800}, "phone": {"width": 390, "height": 844}}
SHOTS_DIR = Path(".ui-shots")
START_TIMEOUT = 30.0


# ── the instance ──────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Served:
    url: str
    user: str
    password: str


@contextmanager
def instance_server(root: Path, port: int = PORT) -> Generator[Served]:
    """autodo with the synthetic world, in a fresh state folder under ``root``, on 127.0.0.1."""
    from autodo.adapters.web.app import HERE, create_web_app
    from autodo.adapters.web.server import build_server
    from tests.fixtures.instance import PASSWORD
    from tests.fixtures.site import make_site
    from tools.world import load, seeded

    claimed = seeded(root / "state")
    site = make_site(claimed.instance, claimed.clock, built=HERE / "built")
    files = site.tls.files
    app = create_web_app(site.context())
    server = build_server(app, HOST, port, files.server_cert, files.server_key, quiet=True)
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((HOST, port))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        deadline = time.monotonic() + START_TIMEOUT
        while not server.started:
            if time.monotonic() > deadline or not thread.is_alive():
                raise RuntimeError("autodo did not start")
            time.sleep(0.02)
        try:
            url = f"https://{HOST}:{sock.getsockname()[1]}"
            yield Served(url, load()["user"]["login"], PASSWORD)
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            claimed.instance.close()


# ── the dev server ────────────────────────────────────────────────────────────
def dev_server(api: str, port: int = DEV_PORT) -> tuple[list[str], dict[str, str]]:
    """The frontend's dev server on 127.0.0.1, sending ``/api`` to the instance at ``api``."""
    command = ["npx", "--no-install", "vite", "--host", HOST, "--port", str(port), "--strictPort"]
    return command, os.environ | {"AUTODO_API": api}


def preview(port: int, dev_port: int) -> int:
    if not (FRONTEND / "node_modules").is_dir():
        subprocess.run(["npm", "ci"], cwd=FRONTEND, check=True)
    with (
        tempfile.TemporaryDirectory(prefix="autodo-preview-") as tmp,
        instance_server(Path(tmp), port) as served,
    ):
        command, env = dev_server(served.url, dev_port)
        vite = subprocess.Popen(command, cwd=FRONTEND, env=env)
        url = f"http://{HOST}:{dev_port}/"
        print(f"preview: {url}  (log in as {served.user} / {served.password}; synthetic data)")
        try:
            vite.wait()
        except KeyboardInterrupt:
            pass
        finally:
            vite.terminate()
            with suppress(subprocess.TimeoutExpired):
                vite.wait(timeout=10)
    return 0


# ── screenshots ───────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Shot:
    screen: str
    size: str
    scheme: str

    @property
    def path(self) -> str:
        return SCREENS[self.screen]

    @property
    def file(self) -> str:
        return f"{self.screen}-{self.size}-{self.scheme}.png"


def shot_plan(
    screens: Sequence[str] = (),
    schemes: Sequence[str] = SCHEMES,
    sizes: Sequence[str] = tuple(SIZES),
) -> list[Shot]:
    unknown = [s for s in screens if s not in SCREENS]
    if unknown:
        raise SystemExit(f"unknown screen {', '.join(unknown)}: use {', '.join(SCREENS)}")
    return [
        Shot(screen, size, scheme)
        for size in sizes
        for scheme in schemes
        for screen in screens or SCREENS
    ]


@dataclass(frozen=True)
class ShotsArgs:
    plan: list[Shot]
    out: Path


def parse_shots(argv: Sequence[str]) -> ShotsArgs:
    parser = argparse.ArgumentParser(prog="scripts/ui shots")
    parser.add_argument("screens", nargs="*", help=f"screens: {', '.join(SCREENS)}")
    parser.add_argument("--light", action="store_const", const="light", dest="scheme")
    parser.add_argument("--dark", action="store_const", const="dark", dest="scheme")
    parser.add_argument("--desktop", action="store_const", const="desktop", dest="size")
    parser.add_argument("--phone", action="store_const", const="phone", dest="size")
    parser.add_argument("--out", type=Path, default=SHOTS_DIR, help=f"folder (default {SHOTS_DIR})")
    args = parser.parse_args(argv)
    schemes = (args.scheme,) if args.scheme else SCHEMES
    sizes = (args.size,) if args.size else tuple(SIZES)
    return ShotsArgs(shot_plan(args.screens, schemes, sizes), args.out)


def take(
    plan: Sequence[Shot], out: Path, url: str, user: str, password: str, browser: Any = None
) -> list[Path]:
    """Screenshots of ``plan`` from the app at ``url``, logged in as ``user``; their files. Uses
    ``browser`` when given, else starts Chromium."""
    if browser is not None:
        return _take(browser, plan, out, url, user, password)
    from playwright.sync_api import sync_playwright

    chromium = os.environ.get("AUTODO_PLAYWRIGHT_CHROMIUM") or None
    with sync_playwright() as p:
        started = p.chromium.launch(executable_path=chromium)
        try:
            return _take(started, plan, out, url, user, password)
        finally:
            started.close()


def _take(
    browser: Any, plan: Sequence[Shot], out: Path, url: str, user: str, password: str
) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for size in dict.fromkeys(s.size for s in plan):
        for scheme in dict.fromkeys(s.scheme for s in plan if s.size == size):
            context = browser.new_context(
                ignore_https_errors=True, viewport=SIZES[size], color_scheme=scheme
            )
            page = context.new_page()
            _log_in(page, url, user, password)
            for shot in (s for s in plan if s.size == size and s.scheme == scheme):
                page.goto(f"{url}{shot.path}")
                page.wait_for_load_state("networkidle")
                file = out / shot.file
                page.screenshot(path=str(file), full_page=True)
                print(file, flush=True)
                written.append(file)
            context.close()
    return written


def _away_from_login(found: str) -> bool:
    return not found.endswith("/login")


def _log_in(page: Any, url: str, user: str, password: str) -> None:
    page.goto(f"{url}/login")
    page.get_by_label("Login name").fill(user)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Log in").click()
    page.wait_for_url(_away_from_login)
    page.wait_for_load_state("networkidle")


def shots(argv: Sequence[str]) -> int:
    from autodo.adapters.web.app import HERE

    args = parse_shots(argv)
    if not (HERE / "built" / "index.html").is_file():
        subprocess.run(["npm", "run", "build"], cwd=FRONTEND, check=True)
    with (
        tempfile.TemporaryDirectory(prefix="autodo-shots-") as tmp,
        instance_server(Path(tmp), 0) as served,
    ):
        take(args.plan, args.out, served.url, served.user, served.password)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    command = args.pop(0) if args else "preview"
    if command == "preview":
        parser = argparse.ArgumentParser(prog="scripts/ui preview")
        parser.add_argument("--port", type=int, default=PORT, help="autodo's port")
        parser.add_argument("--dev-port", type=int, default=DEV_PORT, help="the dev server's port")
        opts = parser.parse_args(args)
        return preview(opts.port, opts.dev_port)
    if command == "shots":
        return shots(args)
    print(f"unknown command {command!r}: use preview or shots", file=sys.stderr)
    return 2
