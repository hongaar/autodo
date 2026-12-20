"""Tailscale inside the container: the public calendar feed (CAL-009) and the app on the
household's tailnet (WEB-006; constitution P1).

While a public feed is on or the instance is open on the tailnet, ``tailscaled`` runs in userspace
networking mode (no TUN device, no added privilege) as the tailnet device ``autodo``. Funnel
publishes public port 8443 to the feed-only listener on the container's loopback; ``serve`` gives
the tailnet, and only the tailnet, port 443 to the app. Its TCP goes only through autodo's
host-checking ``CONNECT`` proxy, to Tailscale's coordination server and relays; peers are reached
through relays only (``TS_DEBUG_ALWAYS_USE_DERP``), and nothing is logged to Tailscale
(``--no-logs-no-support``). The auth key goes to ``tailscale up`` in a file that is deleted at once,
never on a command line.

In that mode ``tailscaled`` hands a tailnet device's connection to the container's loopback by
dialling it from its own process, so while it runs the proxies, and the app unless it is open on
the tailnet, refuse a loopback client whose end of the connection ``tailscaled`` holds (CAL-014).
They find that end in the kernel's socket table and look for it among ``tailscaled``'s open files,
without asking it.
"""

from __future__ import annotations

import contextlib
import ipaddress
import json
import logging
import os
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from autodo.adapters.net.egress import Allowlist, ConnectProxy
from autodo.adapters.net.tailnet import CALLERS, EGRESS_HOST
from autodo.calendar_feed import FEED_PORT, TAILNET_PORT, Published

log = logging.getLogger(__name__)

HOSTS = (
    "controlplane.tailscale.com",
    "login.tailscale.com",
    ".tailscale.com",
    "acme-v02.api.letsencrypt.org",
)
"""Tailscale's coordination server, by suffix its relays, and Let's Encrypt for the ``ts.net``
name's certificate: the only hosts it may reach."""
HOSTNAME = "autodo"
STARTUP_SECONDS = 20.0
COMMAND_SECONDS = 90.0
PROC = Path("/proc")


def _problem(output: str, default: str) -> str:
    """Which of CAL-011's reasons a failed command's output names."""
    text = output.lower()
    if "funnel" in text and ("not" in text or "attribute" in text or "policy" in text):
        return "funnel_not_allowed"
    if ("auth" in text and "key" in text) or "invalid key" in text or "expired" in text:
        return "key_refused"
    return default


class TailscalePublisher:
    """Starts and stops Tailscale, with Funnel for the feed-only listener's port and ``serve`` for
    the app's."""

    def __init__(
        self,
        state_dir: Path,
        bin_dir: Path | None = None,
        connect: Callable[[str, int], socket.socket] | None = None,
        on_change: Callable[[str, str | None], None] | None = None,
    ) -> None:
        self.state_dir = state_dir
        self.tailscale = str(bin_dir / "tailscale") if bin_dir else "tailscale"
        self.tailscaled = str(bin_dir / "tailscaled") if bin_dir else "tailscaled"
        self.connect = connect
        self.on_change: Callable[[str, str | None], None] = on_change or _nothing
        self._lock = threading.Lock()
        self._daemon: subprocess.Popen[bytes] | None = None
        self._proxy: ConnectProxy | None = None
        self._run: Path | None = None
        self._key: str | None = None
        self._feed: int | None = None
        """The feed-only listener's port while Funnel publishes it."""
        self._app: int | None = None
        """The app's port while the tailnet is served."""
        self._state = Published(problem="offline")
        self.proc = PROC

    # ── what the Calendar and health show ───────────────────────────────────
    def state(self) -> Published:
        return self._state

    @property
    def running(self) -> bool:
        return self._daemon is not None

    def serves(self, feed: int | None, app: int | None) -> bool:
        """Whether it is up and publishes exactly these ports."""
        return self._state.host is not None and (self._feed, self._app) == (feed, app)

    # ── start and stop ──────────────────────────────────────────────────────
    def start(self, key: str, feed: int | None, app: int | None = None) -> None:
        """Publish the feed-only listener's port ``feed`` with Funnel and serve the app's port
        ``app`` to the tailnet, either or both; blocks until done or failed (run it in a thread).

        A running Tailscale with the same key only changes what it serves (CAL-016.b).
        """
        with self._lock:
            running = self._daemon is not None and self._daemon.poll() is None
            if running and key == self._key and self._state.host is not None:
                self._change(feed, app)
                return
            was_feed = self._state.feed
            self._stop()
            self._state = Published(problem="starting")
            try:
                self._start_daemon()
                self._key = key
                self._up(key)
                # Only what is asked for: drop the serve settings its state kept (CAL-016).
                self._cli("serve", "reset", fail="offline")
                host = self._host()
            except _Failed as failed:
                self._state = Published(problem=failed.problem)
                log.warning("Tailscale did not come up: %s", failed.problem)
                if was_feed:
                    self.on_change("calendar.funnel_down", None)
                return
            self._state = Published(host=host)
            self._change(feed, app)

    def _change(self, feed: int | None, app: int | None) -> None:
        """Serve the app to the tailnet and publish the feed as asked; change only what differs."""
        host = self._state.host
        problem: str | None = None
        if app != self._app:
            try:
                if self._app is not None:
                    self._cli("serve", f"--https={TAILNET_PORT}", "off", fail="offline")
                    self._app = None
                if app is not None:
                    self._serve(app)
                    self._app = app
            except _Failed as failed:
                problem = failed.problem
        if feed != self._feed:
            try:
                if self._feed is not None:
                    self._cli("funnel", f"--https={FEED_PORT}", "off", fail="offline")
                    self._feed = None
                    self.on_change("calendar.funnel_down", None)
                if feed is not None:
                    self._funnel(feed)
                    self._feed = feed
                    self.on_change("calendar.funnel_up", host)
                    log.info("the public calendar feed is on the internet at %s", host)
            except _Failed as failed:
                problem = problem or failed.problem
        CALLERS.app_open = self._app is not None
        self._state = Published(
            host=host, problem=problem, feed=self._feed is not None, tailnet=self._app is not None
        )

    def stop(self) -> None:
        with self._lock:
            was = self._state.feed
            self._stop()
            self._state = Published(problem="offline")
            if was:
                self.on_change("calendar.funnel_down", None)

    # ── the steps ───────────────────────────────────────────────────────────
    def _start_daemon(self) -> None:
        self.state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._run = Path(tempfile.mkdtemp(prefix="autodo-tailscale-"))
        # Its own connections out come from its own process, like a tailnet device it forwards, so
        # the proxy listens where it never forwards one (CAL-014.f).
        proxy = ConnectProxy(
            Allowlist(HOSTS, "calendar feed (Tailscale)"), self.connect, host=EGRESS_HOST
        )
        self._proxy = proxy.__enter__()
        env = {
            **{k: v for k, v in os.environ.items() if not k.upper().endswith("_PROXY")},
            "HTTPS_PROXY": proxy.url,
            "HTTP_PROXY": proxy.url,
            "TS_DEBUG_ALWAYS_USE_DERP": "true",
        }
        try:
            self._daemon = subprocess.Popen(
                [
                    self.tailscaled,
                    "--tun=userspace-networking",
                    f"--statedir={self.state_dir}",
                    f"--socket={self._socket()}",
                    "--no-logs-no-support",
                ],
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError as exc:
            raise _Failed("offline") from exc
        deadline = time.monotonic() + STARTUP_SECONDS
        while not self._socket().exists():
            if self._daemon.poll() is not None or time.monotonic() > deadline:
                raise _Failed("offline")
            time.sleep(0.05)
        CALLERS.add(self.forwarded)

    def _up(self, key: str) -> None:
        run = self._running_dir()
        key_file = run / "auth-key"
        key_file.touch(mode=0o600)
        key_file.write_text(key, encoding="utf-8")
        try:
            self._cli("up", f"--auth-key=file:{key_file}", f"--hostname={HOSTNAME}", fail="offline")
        finally:
            key_file.unlink(missing_ok=True)

    def _funnel(self, port: int) -> None:
        """Public port 8443 to the feed-only listener, and nothing else public (CAL-016)."""
        self._cli(
            "funnel", "--bg", f"--https={FEED_PORT}", f"http://127.0.0.1:{port}", fail="offline"
        )

    def _serve(self, port: int) -> None:
        """Port 443 to the app, for the tailnet only: never Funnel (WEB-006)."""
        self._cli(
            "serve",
            "--bg",
            f"--https={TAILNET_PORT}",
            f"https+insecure://127.0.0.1:{port}",
            fail="offline",
        )

    def _host(self) -> str:
        found: dict[str, Any] = json.loads(self._cli("status", "--json", fail="offline"))
        own: dict[str, Any] = found.get("Self") or {}
        name = str(own.get("DNSName") or "").rstrip(".")
        if not name:
            raise _Failed("offline")
        return name

    def _cli(self, *args: str, fail: str) -> str:
        try:
            done = subprocess.run(
                [self.tailscale, f"--socket={self._socket()}", *args],
                capture_output=True,
                text=True,
                timeout=COMMAND_SECONDS,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise _Failed(fail) from exc
        if done.returncode != 0:
            raise _Failed(_problem(done.stdout + done.stderr, fail))
        return done.stdout

    def _running_dir(self) -> Path:
        if self._run is None:
            raise _Failed("offline")
        return self._run

    def _socket(self) -> Path:
        return self._running_dir() / "tailscaled.sock"

    def forwarded(self, address: str, port: int, to: int | None = None) -> bool:
        """Whether ``tailscaled`` holds this loopback client's end of the connection (CAL-014).

        ``to`` is the port the client connected to. A client whose end can't be found counts as
        forwarded.
        """
        daemon = self._daemon
        if daemon is None or daemon.poll() is not None:
            return False
        ip = _ip(address)
        if ip is None or not ip.is_loopback or ip.version != 4:
            return False  # tailscaled dials 127.0.0.1 only
        try:
            inodes = _sockets(self.proc, ip, port, to)
            held = _held(self.proc, daemon.pid)
        except OSError as exc:
            log.warning("refused a loopback client: could not check who holds it (%s)", exc)
            return True
        if not inodes:
            log.warning("refused a loopback client: its end of the connection is gone")
            return True
        return bool(inodes & held)

    def _stop(self) -> None:
        CALLERS.discard(self.forwarded)
        CALLERS.app_open = False
        feed = self._feed
        self._key, self._feed, self._app = None, None, None
        if self._daemon is not None:
            if self._daemon.poll() is None:
                with contextlib.suppress(_Failed):
                    if feed is not None:
                        self._cli("funnel", f"--https={FEED_PORT}", "off", fail="offline")
                    self._cli("serve", "reset", fail="offline")
                self._daemon.terminate()
                try:
                    self._daemon.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    self._daemon.kill()
                    self._daemon.wait()
            self._daemon = None
        if self._proxy is not None:
            self._proxy.__exit__(None, None, None)
            self._proxy = None
        if self._run is not None:
            shutil.rmtree(self._run, ignore_errors=True)
            self._run = None


def _ip(address: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    try:
        ip = ipaddress.ip_address(address.split("%", 1)[0])
    except ValueError:
        return None
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        return ip.ipv4_mapped
    return ip


def _sockets(proc: Path, ip: ipaddress.IPv4Address, port: int, to: int | None) -> set[int]:
    """The inodes of the TCP sockets bound to ``ip:port`` (connected to port ``to``, if given)."""
    local = f"{int.from_bytes(ip.packed, 'little'):08X}:{port:04X}"
    mapped = f"0000000000000000FFFF0000{local}"
    found: set[int] = set()
    for table in ("tcp", "tcp6"):
        path = proc / "net" / table
        if table == "tcp6" and not path.exists():
            continue  # a kernel without IPv6
        for line in path.read_text().splitlines()[1:]:
            fields = line.split()
            if len(fields) < 10 or fields[1] not in (local, mapped):
                continue
            if to is not None and int(fields[2].rsplit(":", 1)[1], 16) != to:
                continue
            if fields[9] != "0":
                found.add(int(fields[9]))
    return found


def _held(proc: Path, pid: int) -> set[int]:
    """The socket inodes among process ``pid``'s open files."""
    held: set[int] = set()
    fds = proc / str(pid) / "fd"
    for fd in fds.iterdir():
        try:
            target = str(fd.readlink())
        except OSError:
            continue  # closed meanwhile
        if target.startswith("socket:["):
            held.add(int(target[8:-1]))
    return held


def _nothing(_code: str, _host: str | None) -> None:
    return None


class _Failed(Exception):
    def __init__(self, problem: str) -> None:
        super().__init__(problem)
        self.problem = problem
