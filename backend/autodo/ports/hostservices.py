"""Port for finding a service on the computer that runs the container (CON-013, CON-014)."""

from __future__ import annotations

from typing import Literal, Protocol

ServiceProtocol = Literal["imap", "http"]


class HostProbe(Protocol):
    """Looks at an address without logging in: name resolution and a first answer only."""

    def resolve(self, name: str) -> list[str]:
        """The IP addresses ``name`` resolves to; an IP literal resolves to itself. Empty when
        it doesn't resolve."""
        ...

    def answers(self, address: str, port: int, protocol: ServiceProtocol, timeout: float) -> bool:
        """True when ``address:port`` answers as ``protocol`` does within ``timeout`` seconds:
        an IMAP greeting (``* OK``) or any HTTP response. Sends no login and no credential."""
        ...
