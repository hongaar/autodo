"""Finding a service on this computer from inside the container (CON-013, CON-014).

A local mail bridge, Ollama or LM Studio listens on the computer that runs the container. Each
runtime reaches that computer under another name: Docker Desktop as ``host.docker.internal``,
Podman as ``host.containers.internal``, ``wslc`` at the address the host's published connections
arrive from (design D2 of ``launcher-windows-wslc``). A preset tries them in order and fills in
the first that answers. Checks stay on this computer and the LAN (WEB-002 ranges) and send no
login.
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
class HostService:
    """A service on this computer: what a preset looks for."""

    name: str
    port: int
    protocol: ServiceProtocol


BRIDGE = HostService("Proton Bridge", 1143, "imap")
OLLAMA = HostService("Ollama", 11434, "http")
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


def _check(probe: HostProbe, host: str, service: HostService, deadline: float) -> bool:
    addresses = probe.resolve(host)
    # CON-014: a name that points beyond this computer and the LAN is skipped, unopened.
    if not addresses or not all(local(a) for a in addresses):
        return False
    for address in addresses:
        left = deadline - time.monotonic()
        if left <= 0:
            return False
        if probe.answers(address, service.port, service.protocol, left):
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
) -> str | None:
    """The first candidate host where ``service`` answers, within ``seconds`` overall, or None."""
    hosts = candidates(ui_source)
    deadline = time.monotonic() + seconds
    pool = ThreadPoolExecutor(max_workers=len(hosts), thread_name_prefix="autodo-find-host")
    try:
        checks: list[tuple[str, Future[bool]]] = [
            (h, pool.submit(_check, probe, h, service, deadline)) for h in hosts
        ]
        for host, check in checks:
            left = deadline - time.monotonic()
            if left <= 0:
                return None
            if _answered(check, left):
                return host
        return None
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
