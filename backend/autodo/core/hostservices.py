"""Finding a service on this computer from inside the container (CON-013, CON-014).

A local mail bridge, Ollama or LM Studio listens on the computer that runs the container. Each
runtime reaches that computer under another name: Docker Desktop as ``host.docker.internal``,
Podman as ``host.containers.internal``, ``wslc`` at the address the host's published connections
arrive from (design D2 of ``launcher-windows-wslc``). A mail bridge or Ollama may also run in
its own container next to autodo, as on a NAS, where its service name is the host and the port is
the one its image listens on. A preset tries them in order and fills in the first that answers.
Checks stay on this computer and the LAN (WEB-002 ranges) and send no login.
"""

from __future__ import annotations

import ipaddress
import time
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass

from autodo.core.clients import ALLOWED_NETWORKS
from autodo.ports.hostservices import HostProbe, ServiceProtocol

GATEWAY_NAMES = ("host.docker.internal", "host.containers.internal")
LOOPBACK = "127.0.0.1"
OVERALL_SECONDS = 3.0


@dataclass(frozen=True, slots=True)
class Endpoint:
    """Where a service answered: a host and its port."""

    host: str
    port: int


@dataclass(frozen=True, slots=True)
class HostService:
    """A service on this computer: what a preset looks for."""

    name: str
    port: int
    protocol: ServiceProtocol
    neighbours: tuple[Endpoint, ...] = ()
    """The service in its own container next to autodo, tried after this computer (CON-013)."""


BRIDGE = HostService(
    "Proton Bridge",
    1143,
    "imap",
    neighbours=tuple(
        Endpoint(name, 143) for name in ("bridge", "proton-bridge", "protonmail-bridge")
    ),
)
OLLAMA = HostService(
    "Ollama",
    11434,
    "http",
    neighbours=tuple(Endpoint(name, 11434) for name in ("ollama", "autodo-ollama")),
)
LM_STUDIO = HostService("LM Studio", 1234, "http")


def _ip(text: str | None) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    if not text:
        return None
    try:
        ip = ipaddress.ip_address(text.split("%", 1)[0])
    except ValueError:
        return None
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        return ip.ipv4_mapped
    return ip


def local(address: str) -> bool:
    """Loopback, private or link-local: an address on this computer or its LAN (WEB-002)."""
    ip = _ip(address)
    return ip is not None and any(ip.version == n.version and ip in n for n in ALLOWED_NETWORKS)


def candidates(ui_source: str | None) -> list[str]:
    """The hosts to try, in order (CON-013). ``ui_source`` is the address the user's own request
    arrived from; it counts unless it is loopback, which is the container itself."""
    found = [*GATEWAY_NAMES]
    ip = _ip(ui_source)
    if ip is not None and not ip.is_loopback and local(str(ip)):
        found.append(str(ip))
    found.append(LOOPBACK)
    return list(dict.fromkeys(found))


def endpoints(service: HostService, ui_source: str | None) -> list[Endpoint]:
    """Every place to try, in order: this computer's names on the service's port, then the
    service's own containers next to autodo (CON-013)."""
    here = [Endpoint(host, service.port) for host in candidates(ui_source)]
    return [*here, *service.neighbours]


def _check(probe: HostProbe, at: Endpoint, service: HostService, deadline: float) -> bool:
    addresses = probe.resolve(at.host)
    # CON-014: a name that points beyond this computer and the LAN is skipped, unopened.
    if not addresses or not all(local(a) for a in addresses):
        return False
    for address in addresses:
        left = deadline - time.monotonic()
        if left <= 0:
            return False
        if probe.answers(address, at.port, service.protocol, left):
            return True
    return False


def _answered(check: Future[bool], seconds: float) -> bool:
    """A check's outcome; one that fails or runs out of time counts as not answering."""
    try:
        return check.result(timeout=seconds)
    except Exception:
        return False


def find_host(
    service: HostService,
    ui_source: str | None,
    probe: HostProbe,
    seconds: float = OVERALL_SECONDS,
) -> Endpoint | None:
    """The first place where ``service`` answers, within ``seconds`` overall, or None."""
    places = endpoints(service, ui_source)
    deadline = time.monotonic() + seconds
    pool = ThreadPoolExecutor(max_workers=len(places), thread_name_prefix="autodo-find-host")
    try:
        checks: list[tuple[Endpoint, Future[bool]]] = [
            (at, pool.submit(_check, probe, at, service, deadline)) for at in places
        ]
        for at, check in checks:
            left = deadline - time.monotonic()
            if left <= 0:
                return None
            if _answered(check, left):
                return at
        return None
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
