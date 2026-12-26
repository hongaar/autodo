"""Tailscale inside the container: the public calendar feed (CAL-009) and the app on the
household's tailnet (WEB-006; constitution P1).

Each has a tailnet device of its own, as a port of one is either public or tailnet-only, and both
need 443: ``autodo-feed``, whose Funnel publishes the feed-only listener on the container's
loopback, and ``autodo``, which ``serve`` gives the tailnet, and only the tailnet, the app on. A
device is a ``tailscaled`` in userspace networking mode (no TUN device, no added privilege) that
runs only while it is asked for. Its TCP goes only through autodo's host-checking ``CONNECT`` proxy,
to Tailscale's coordination server and relays; peers are reached through relays only
(``TS_DEBUG_ALWAYS_USE_DERP``), and nothing is logged to Tailscale (``--no-logs-no-support``). The
auth key goes to ``tailscale up`` in a file that is deleted at once, never on a command line.

The key is needed once: after that Tailscale's own state, in ``/state``, signs the device in. With
it the app's device comes back after a restart, while autodo is still locked and the key can't be
read (WEB-009).

In that mode ``tailscaled`` hands a tailnet device's connection to the container's loopback by
dialling it from its own process, so while it runs the proxies refuse a loopback client whose end of
the connection ``tailscaled`` holds, and so does the app, unless it is the app's own device
(CAL-014). They find that end in the kernel's socket table and look for it among ``tailscaled``'s
open files, without asking it.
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
from autodo.calendar_feed import Published

log = logging.getLogger(__name__)

HOSTS = (
    "controlplane.tailscale.com",
    "login.tailscale.com",
    ".tailscale.com",
    "acme-v02.api.letsencrypt.org",
)
"""Tailscale's coordination server, by suffix its relays, and Let's Encrypt for the ``ts.net``
name's certificate: the only hosts it may reach."""
APP_NAME = "autodo"
FEED_NAME = "autodo-feed"
HTTPS = "--https=443"
"""The port each device publishes on: a link needs no port, which Proton Calendar refuses."""
STARTUP_SECONDS = 20.0
COMMAND_SECONDS = 90.0
RECONNECT_SECONDS = 60
"""How long an attempt without the key waits for Tailscale."""
STATE = "tailscaled.state"
"""Where ``tailscaled`` keeps a device's sign-in, in its state folder."""
OFF = "off"
"""Next to it while the device was turned off, so that nothing brings it back but the key."""
PROC = Path("/proc")


def _problem(output: str, default: str) -> str:
    """Which of CAL-011's reasons a failed command's output names."""
    text = output.lower()
    if "to authenticate, visit" in text:
        return "key_refused"  # Tailscale no longer knows the device: it needs the key
    if "funnel" in text and ("not" in text or "attribute" in text or "policy" in text):
        return "funnel_not_allowed"
    if ("auth" in text and "key" in text) or "invalid key" in text or "expired" in text:
        return "key_refused"
    return default


class TailscalePublisher:
    """The two devices: ``feed`` with Funnel for the feed-only listener's port, and ``app`` with
    ``serve`` for the app's."""

    def __init__(
        self,
        root: Path,
        bin_dir: Path | None = None,
        connect: Callable[[str, int], socket.socket] | None = None,
    ) -> None:
        self.feed = FeedDevice(root / "tailscale-feed", bin_dir, connect)
        self.app = AppDevice(root / "tailscale", bin_dir, connect)

    # ── what the Calendar and health show ───────────────────────────────────
    def state(self) -> Published:
        return Published(
            tailnet_host=self.app.host,
            tailnet_problem=self.app.problem,
            feed_host=self.feed.host,
            feed_problem=self.feed.problem,
        )

    @property
    def running(self) -> bool:
        return self.feed.running or self.app.running

    def serves(self, feed: int | None, app: int | None) -> bool:
        """Whether exactly these ports are published."""
        return self.feed.publishes(feed) and self.app.publishes(app)

    # ── start and stop ──────────────────────────────────────────────────────
    def start(self, key: str, feed: int | None, app: int | None = None) -> None:
        """Publish the feed-only listener's port ``feed`` and the app's port ``app``, either or
        both; blocks until done or failed (run it in a thread).

        A device that already publishes its port with this key is left alone (CAL-016.b), and
        neither waits for the other.
        """
        other = threading.Thread(
            target=self.app.follow, args=(key, app), name="tailscale-app", daemon=True
        )
        other.start()
        self.feed.follow(key, feed)
        other.join()

    def stop(self) -> None:
        """Turned off: neither comes back without the key."""
        self.feed.stop()
        self.app.stop()

    def interrupt(self) -> None:
        """autodo stops: don't wait for Tailscale to answer."""
        self.feed.interrupt()
        self.app.interrupt()

    def close(self) -> None:
        """autodo stops: what is on now may come back after the restart."""
        self.feed.close()
        self.app.close()


class Device:
    """One tailnet device: a ``tailscaled`` that publishes one loopback port."""

    name: str
    """The host name it asks for in the tailnet."""
    label: str
    """What its proxy's refusals are logged as."""

    def __init__(
        self,
        state_dir: Path,
        bin_dir: Path | None = None,
        connect: Callable[[str, int], socket.socket] | None = None,
    ) -> None:
        self.state_dir = state_dir
        self.tailscale = str(bin_dir / "tailscale") if bin_dir else "tailscale"
        self.tailscaled = str(bin_dir / "tailscaled") if bin_dir else "tailscaled"
        self.connect = connect
        self.host: str | None = None
        """Its ``ts.net`` name while it publishes its port."""
        self.problem: str | None = "offline"
        self.proc = PROC
        self._lock = threading.Lock()
        self._daemon: subprocess.Popen[bytes] | None = None
        self._proxy: ConnectProxy | None = None
        self._run: Path | None = None
        self._key: str | None = None
        self._port: int | None = None

    # ── what each device does with its port ─────────────────────────────────
    def _publish(self, port: int) -> None:
        raise NotImplementedError

    def _up_as(self, host: str) -> None:
        """It publishes its port now, as ``host``."""

    def _down(self) -> None:
        """It no longer publishes its port."""

    # ── start and stop ──────────────────────────────────────────────────────
    @property
    def running(self) -> bool:
        return self._daemon is not None

    def publishes(self, port: int | None) -> bool:
        """Whether it publishes this port; for ``None``, whether it is off."""
        if port is None:
            return not self.running
        return self.host is not None and self._port == port

    def follow(self, key: str, port: int | None) -> None:
        """Publish ``port`` with this key, or stop without a port."""
        if port is None:
            self.stop()
            return
        with self._lock:
            if self._alive() and self.publishes(port) and self._key in (key, None):
                self._key = key  # it may have come back without one: whoever logs in uses it now
                return
            self._bring_up(key, port)

    def reconnect(self, port: int) -> bool:
        """Publish ``port`` again with the sign-in Tailscale kept, without the key (WEB-009.a).

        Whether another attempt could help: not once it is up, was turned off, never signed in, or
        is no longer known to Tailscale.
        """
        with self._lock:
            if self._alive() and self.publishes(port):
                return False
            if not (self.state_dir / STATE).exists() or (self.state_dir / OFF).exists():
                return False
            self._bring_up(None, port)
            return self.problem == "offline"

    def _alive(self) -> bool:
        return self._daemon is not None and self._daemon.poll() is None

    def _bring_up(self, key: str | None, port: int) -> None:
        """Start it over and publish ``port``; :attr:`problem` says why when it failed."""
        self._stop()
        self.problem = "starting"
        try:
            self._start_daemon()
            self._join(key)
            # Only what is asked for: drop the serve settings its state kept (CAL-016).
            self._cli("serve", "reset", fail="offline")
            host = self._name()
            self._publish(port)
        except _Failed as failed:
            self.problem = failed.problem
            log.warning("Tailscale (%s) did not come up: %s", self.name, failed.problem)
            return
        (self.state_dir / OFF).unlink(missing_ok=True)
        self._key, self._port = key, port
        self.host, self.problem = host, None
        self._up_as(host)

    def stop(self) -> None:
        """Turned off: it stays off until it is started with the key."""
        with self._lock:
            if self.state_dir.exists():
                (self.state_dir / OFF).touch(mode=0o600)
            self._stop()
            self.problem = "offline"

    def interrupt(self) -> None:
        """End an attempt that still waits for Tailscale's answer, by ending ``tailscaled``."""
        daemon = self._daemon
        if daemon is not None and self.host is None:
            daemon.terminate()

    def close(self) -> None:
        """Stopped with autodo; after the restart it may reconnect."""
        with self._lock:
            self._stop()
            self.problem = "offline"

    # ── the steps ───────────────────────────────────────────────────────────
    def _start_daemon(self) -> None:
        self.state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._run = Path(tempfile.mkdtemp(prefix="autodo-tailscale-"))
        # Its own connections out come from its own process, like a tailnet device it forwards, so
        # the proxy listens where it never forwards one (CAL-014.f).
        proxy = ConnectProxy(Allowlist(HOSTS, self.label), self.connect, host=EGRESS_HOST)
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

    def _join(self, key: str | None) -> None:
        name = f"--hostname={self.name}"
        if key is None:
            self._cli("up", name, f"--timeout={RECONNECT_SECONDS}s", fail="offline")
            return
        run = self._running_dir()
        key_file = run / "auth-key"
        key_file.touch(mode=0o600)
        key_file.write_text(key, encoding="utf-8")
        try:
            self._cli("up", f"--auth-key=file:{key_file}", name, fail="offline")
        finally:
            key_file.unlink(missing_ok=True)

    def _name(self) -> str:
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
        published = self.host is not None
        self.host, self._key, self._port = None, None, None
        if self._daemon is not None:
            if self._daemon.poll() is None:
                with contextlib.suppress(_Failed):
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
        if published:
            self._down()


class FeedDevice(Device):
    """The internet's way to the feed-only listener, and to nothing else (CAL-009, CAL-016)."""

    name = FEED_NAME
    label = "calendar feed (Tailscale)"
    on_change: Callable[[str, str | None], None] | None = None
    """Told when Funnel goes up, with its name, and down."""

    def _publish(self, port: int) -> None:
        self._cli("funnel", "--bg", HTTPS, f"http://127.0.0.1:{port}", fail="offline")

    def _up_as(self, host: str) -> None:
        log.info("the public calendar feed is on the internet at %s", host)
        if self.on_change is not None:
            self.on_change("calendar.funnel_up", host)

    def _down(self) -> None:
        if self.on_change is not None:
            self.on_change("calendar.funnel_down", None)


class AppDevice(Device):
    """The app for the household's tailnet only, never through Funnel (WEB-006)."""

    name = APP_NAME
    label = "app on the tailnet (Tailscale)"

    def _publish(self, port: int) -> None:
        self._cli("serve", "--bg", HTTPS, f"https+insecure://127.0.0.1:{port}", fail="offline")

    def _up_as(self, host: str) -> None:
        CALLERS.app = self.forwarded

    def _down(self) -> None:
        CALLERS.app = None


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


class _Failed(Exception):
    def __init__(self, problem: str) -> None:
        super().__init__(problem)
        self.problem = problem
