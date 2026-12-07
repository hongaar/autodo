"""A fake host-service probe (CON-013): names resolve and ports answer only as a test says."""

from __future__ import annotations

from dataclasses import dataclass, field

from autodo.ports.hostservices import ServiceProtocol


@dataclass
class FakeHostProbe:
    """``names`` maps a host name to its addresses (an IP literal resolves to itself);
    ``open`` holds the ``(address, port)`` pairs that answer. Nothing answers by default."""

    names: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    open: set[tuple[str, int]] = field(default_factory=set[tuple[str, int]])
    tried: list[tuple[str, int, str]] = field(default_factory=list[tuple[str, int, str]])

    def resolve(self, name: str) -> list[str]:
        if name in self.names:
            return list(self.names[name])
        if name.replace(".", "").isdigit() or ":" in name:
            return [name]
        return []

    def answers(self, address: str, port: int, protocol: ServiceProtocol, timeout: float) -> bool:
        self.tried.append((address, port, protocol))
        return (address, port) in self.open
