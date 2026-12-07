"""Which client addresses may use the dashboard (spec WEB-002, design decision 8).

An explicit list, because ``ipaddress``' ``is_private`` also accepts documentation and other
reserved ranges such as 203.0.113.0/24 and 2001:db8::/32.
"""

from __future__ import annotations

import ipaddress

ALLOWED_NETWORKS = tuple(
    ipaddress.ip_network(net)
    for net in (
        "127.0.0.0/8",
        "10.0.0.0/8",
        "172.16.0.0/12",
        "192.168.0.0/16",
        "169.254.0.0/16",
        "::1/128",
        "fc00::/7",
        "fe80::/10",
    )
)


def client_allowed(address: str | None) -> bool:
    """True for loopback, RFC 1918, IPv6 unique-local and link-local addresses."""
    if not address:
        return False
    try:
        ip = ipaddress.ip_address(address.split("%", 1)[0])
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return any(ip.version == net.version and ip in net for net in ALLOWED_NETWORKS)


def _ip(address: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    try:
        ip = ipaddress.ip_address(address.split("%", 1)[0])
    except ValueError:
        return None
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        return ip.ipv4_mapped
    return ip


def host_only_allowed(address: str | None, gateway: str | None, link_local: bool = False) -> bool:
    """With LAN access off (CTR-005.a): loopback, or the container's default gateway.

    The host's port publish delivers its own local connections from the gateway address; on
    ``wslc`` from a link-local address instead (CTR-005.c), which ``link_local`` allows.
    """
    ip = _ip(address) if address else None
    if ip is None:
        return False
    if ip.is_loopback:
        return True
    if link_local and ip.is_link_local:
        return True
    return gateway is not None and ip == _ip(gateway)


def runtime_client_allowed(
    address: str | None, lan: bool, gateway: str | None, runtime: str = ""
) -> bool:
    """The client rule of a container instance: WEB-002 with LAN on, host-only with it off.

    ``runtime`` is what the launcher reported; ``wslc`` adds link-local addresses (CTR-005.c).
    """
    if lan:
        return client_allowed(address)
    return host_only_allowed(address, gateway, link_local=runtime == "wslc")
