"""Outbound traffic only to declared hosts (constitution P1, spec STO-013).

Two ways in:
- :class:`AllowlistHttp`, an ``httplib2``-compatible transport for Python clients such as the Google
  API client. It refuses a request to any other host before a connection is made.
- :class:`ConnectProxy`, an HTTP ``CONNECT`` proxy on ``127.0.0.1`` for a helper program such as
  the Proton Drive CLI. It tunnels only to declared hosts on port 443 and refuses the rest.

Every refusal is logged with the host.
"""

from __future__ import annotations

import logging
import select
import socket
import threading
from collections.abc import Callable, Iterable
from types import TracebackType
from typing import Any
from urllib.parse import urlsplit

from autodo.adapters.net.tailnet import CALLERS, FORWARDED_TO
from autodo.ports.storage import StorageError

log = logging.getLogger(__name__)

HTTPS_PORT = 443
_BUFFER = 64 * 1024


class HostRefused(StorageError):
    def __init__(self, host: str) -> None:
        self.host = host
        super().__init__(f"refused a connection to {host}: it is not a declared host")


class Allowlist:
    def __init__(self, hosts: Iterable[str], owner: str) -> None:
        self.hosts = frozenset(h.lower().rstrip(".") for h in hosts)
        self.owner = owner

    def allows(self, host: str) -> bool:
        """A declared host, or one under a declared suffix (CON-002.d)."""
        name = host.lower().rstrip(".")
        if name in self.hosts:
            return True
        return any(
            h.startswith(".") and name.endswith(h) and len(name) > len(h) for h in self.hosts
        )

    def check(self, host: str) -> None:
        if not self.allows(host):
            log.warning("%s: refused a connection to undeclared host %s", self.owner, host)
            raise HostRefused(host)

    def check_url(self, url: str) -> None:
        parts = urlsplit(url)
        if parts.scheme != "https":
            log.warning("%s: refused a non-HTTPS request to %s", self.owner, parts.hostname)
            raise HostRefused(parts.hostname or url)
        self.check(parts.hostname or "")


class AllowlistHttp:
    """Wraps an ``httplib2.Http``-like object; only declared hosts are reached (STO-013.a)."""

    def __init__(self, allowlist: Allowlist, inner: Any = None) -> None:
        if inner is None:
            import httplib2

            inner = httplib2.Http(timeout=120)
            inner.follow_redirects = False  # a redirect would reach a host nobody checked
        self.allowlist = allowlist
        self.inner = inner
        self.timeout: object = getattr(inner, "timeout", None)
        self.redirect_codes: frozenset[int] = frozenset(getattr(inner, "redirect_codes", ()))

    def request(
        self,
        uri: str,
        method: str = "GET",
        body: Any = None,
        headers: Any = None,
        redirections: int = 5,
        connection_type: Any = None,
    ) -> Any:
        self.allowlist.check_url(uri)
        return self.inner.request(
            uri,
            method=method,
            body=body,
            headers=headers,
            redirections=redirections,
            connection_type=connection_type,
        )

    def close(self) -> None:
        close: Callable[[], None] | None = getattr(self.inner, "close", None)
        if close is not None:
            close()


def _open_upstream(host: str, port: int) -> socket.socket:
    return socket.create_connection((host, port), timeout=30)


class ConnectProxy:
    """A CONNECT-only proxy for one helper program's call (STO-013.b).

    ``connect`` opens the upstream connection; tests replace it to reach a local server.
    """

    def __init__(
        self,
        allowlist: Allowlist,
        connect: Callable[[str, int], socket.socket] | None = None,
        host: str = "127.0.0.1",
    ) -> None:
        self.allowlist = allowlist
        self._connect: Callable[[str, int], socket.socket] = connect or _open_upstream
        self._server = socket.create_server((host, 0))
        self._server.settimeout(0.2)
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []
        self.refused: list[str] = []
        self.undeclared: list[str] = []
        """Hosts refused because they are not declared (not, say, because they were unreachable)."""

    @property
    def url(self) -> str:
        host, port = self._server.getsockname()[:2]
        return f"http://{host}:{port}"

    def __enter__(self) -> ConnectProxy:
        thread = threading.Thread(target=self._serve, name="egress-proxy", daemon=True)
        thread.start()
        self._threads.append(thread)
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout=2)
        self._server.close()

    def _serve(self) -> None:
        while not self._stop.is_set():
            try:
                client, _ = self._server.accept()
            except TimeoutError:
                continue
            except OSError:
                return
            thread = threading.Thread(target=self._handle, args=(client,), daemon=True)
            thread.start()
            # A long-lived proxy (the calendar feed's Tailscale) keeps only the live threads.
            self._threads = [t for t in self._threads if t.is_alive()]
            self._threads.append(thread)

    def _refuse(self, client: socket.socket, status: str, host: str) -> None:
        self.refused.append(host)
        try:
            client.sendall(f"HTTP/1.1 {status}\r\nContent-Length: 0\r\n\r\n".encode())
        finally:
            client.close()

    def _handle(self, client: socket.socket) -> None:
        client.settimeout(30)
        try:
            address, port = client.getpeername()[:2]
            at, to = client.getsockname()[:2]
        except OSError:
            client.close()
            return
        if at in FORWARDED_TO and CALLERS.forwarded(address, port, to):
            # A tailnet device the feed's Tailscale forwarded to the loopback (CAL-014).
            log.warning("%s: refused a client from the tailnet", self.allowlist.owner)
            client.close()
            return
        try:
            head = b""
            while b"\r\n\r\n" not in head and len(head) < 8192:
                chunk = client.recv(4096)
                if not chunk:
                    client.close()
                    return
                head += chunk
            request_line = head.split(b"\r\n", 1)[0].decode("latin-1")
            parts = request_line.split()
            if len(parts) < 2 or parts[0].upper() != "CONNECT":
                log.warning("%s: refused a non-CONNECT proxy request", self.allowlist.owner)
                self._refuse(client, "405 Method Not Allowed", parts[1] if len(parts) > 1 else "")
                return
            host, _, port_text = parts[1].rpartition(":")
            port = int(port_text) if port_text.isdigit() else 0
            if port != HTTPS_PORT or not self.allowlist.allows(host):
                log.warning(
                    "%s: refused a connection to undeclared host %s:%s",
                    self.allowlist.owner,
                    host,
                    port_text,
                )
                self.undeclared.append(host)
                self._refuse(client, "403 Forbidden", host)
                return
            try:
                upstream = self._connect(host, port)
            except OSError:
                self._refuse(client, "502 Bad Gateway", host)
                return
            client.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
            self._pipe(client, upstream)
        except OSError:
            client.close()

    def _pipe(self, a: socket.socket, b: socket.socket) -> None:
        sockets = [a, b]
        try:
            while not self._stop.is_set():
                readable, _, _ = select.select(sockets, [], [], 0.5)
                for source in readable:
                    data = source.recv(_BUFFER)
                    if not data:
                        return
                    (b if source is a else a).sendall(data)
        finally:
            a.close()
            b.close()
