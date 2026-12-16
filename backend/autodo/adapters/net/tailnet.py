"""Which loopback clients the feed's Tailscale forwarded from a tailnet device (CAL-014).

In userspace networking mode ``tailscaled`` hands a connection to the device's tailnet address to
the same port on the container's loopback, from ``127.0.0.1``. While it runs, it registers here how
to tell such a client, and the app and every ``CONNECT`` proxy refuse one it points out.
"""

from __future__ import annotations

import threading
from collections.abc import Callable

Lookup = Callable[[str, int, int | None], bool]
"""Whether this client address and port, connected to that port, came from the tailnet; ``True``
too when unsure."""


class TailnetCallers:
    def __init__(self) -> None:
        self._lookups: list[Lookup] = []
        self._lock = threading.Lock()

    def add(self, lookup: Lookup) -> None:
        with self._lock:
            self._lookups.append(lookup)

    def discard(self, lookup: Lookup) -> None:
        with self._lock:
            self._lookups = [found for found in self._lookups if found != lookup]

    @property
    def watching(self) -> bool:
        """Whether any Tailscale runs: without one no client is asked about."""
        return bool(self._lookups)

    def forwarded(self, address: str | None, port: int | None, to: int | None = None) -> bool:
        with self._lock:
            lookups = list(self._lookups)
        if not lookups or not address or not port:
            return False
        return any(lookup(address, port, to) for lookup in lookups)


CALLERS = TailnetCallers()
