"""Which loopback clients autodo's Tailscale forwarded from a tailnet device (CAL-014).

In userspace networking mode ``tailscaled`` hands a connection to the device's tailnet address to
the same port on the container's loopback, from ``127.0.0.1``. While it runs, it registers here how
to tell such a client. Every ``CONNECT`` proxy refuses one it points out, and so does the app,
except one from the device that opens the app on the tailnet (WEB-006).
"""

from __future__ import annotations

import threading
from collections.abc import Callable

FORWARDED_TO = frozenset({"127.0.0.1", "::1"})
"""Where ``tailscaled`` hands a tailnet device's connection: never another loopback address, so a
listener on one, such as Tailscale's own way out (CAL-014.f), is out of a tailnet device's reach."""
EGRESS_HOST = "127.0.0.2"
"""The loopback address of the proxy ``tailscaled`` reaches the internet through (CAL-014.f)."""

Lookup = Callable[[str, int, int | None], bool]
"""Whether this client address and port, connected to that port, came from the tailnet; ``True``
too when unsure."""


class TailnetCallers:
    def __init__(self) -> None:
        self._lookups: list[Lookup] = []
        self._lock = threading.Lock()
        self.app: Lookup | None = None
        """Of the device that serves the app to the tailnet: its clients get it, and log in
        (WEB-006)."""

    def add(self, lookup: Lookup) -> None:
        with self._lock:
            self._lookups.append(lookup)

    def discard(self, lookup: Lookup) -> None:
        with self._lock:
            self._lookups = [found for found in self._lookups if found != lookup]

    @property
    def guards_app(self) -> bool:
        """Whether a Tailscale runs whose clients the app refuses; without one it asks nothing."""
        return bool(self._kept_out())

    def forwarded(self, address: str | None, port: int | None, to: int | None = None) -> bool:
        """Whether any Tailscale forwarded this client."""
        with self._lock:
            lookups = list(self._lookups)
        return _any(lookups, address, port, to)

    def kept_from_app(self, address: str | None, port: int | None, to: int | None = None) -> bool:
        """Whether a Tailscale other than the app's own forwarded this client (CAL-014.g)."""
        return _any(self._kept_out(), address, port, to)

    def _kept_out(self) -> list[Lookup]:
        with self._lock:
            return [found for found in self._lookups if found != self.app]


def _any(lookups: list[Lookup], address: str | None, port: int | None, to: int | None) -> bool:
    if not address or not port:
        return False
    return any(lookup(address, port, to) for lookup in lookups)


CALLERS = TailnetCallers()
