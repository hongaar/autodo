"""Validating AI services: kinds, hosts and typed prices (CON-001, CON-019).

The host check is on the URL as typed. Names are not resolved, so DNS cannot change the answer
later: a service is on this computer when its host is a loopback or private IP literal,
``localhost``, a host-gateway name or the name of an Ollama container next to autodo (CON-013).
"""

from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit

from autodo.core.clients import ALLOWED_NETWORKS
from autodo.core.hostservices import OLLAMA
from autodo.core.llm.costs import parse_money
from autodo.ports.llm import ProviderKind, ServiceFields

HOST_GATEWAY_NAMES = frozenset({"localhost", "host.containers.internal", "host.docker.internal"})
NEIGHBOUR_NAMES = frozenset(at.host for at in OLLAMA.neighbours)
NAME_MAX = 64
CANNOT_EMBED = "this kind of service cannot be used for searching by meaning"
KINDS = "choose openai_compatible, anthropic or openrouter"


class ConnectionRejected(Exception):
    """A service a user may not save. The message is user-facing."""


def is_local_host(host: str) -> bool:
    """Loopback, a WEB-002 private range, ``localhost``, a host-gateway name or an Ollama
    container next to autodo (CON-013)."""
    if host.lower() in HOST_GATEWAY_NAMES | NEIGHBOUR_NAMES:
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return any(ip.version == net.version and ip in net for net in ALLOWED_NETWORKS)


def check_price(text: str, what: str) -> int | None:
    """A price a user typed, per million tokens; empty is none (CON-019.c)."""
    if not text.strip():
        return None
    try:
        return parse_money(text)
    except ValueError:
        raise ConnectionRejected(f"the {what} price must be a number of 0 or more") from None


def check_service(name: str, kind: str, base_url: str) -> ServiceFields:
    """A user's service form, validated (CON-001.c)."""
    name = name.strip()
    if not name or len(name) > NAME_MAX or not name.isprintable():
        raise ConnectionRejected(f"the name must be 1 to {NAME_MAX} printable characters")
    try:
        chosen_kind = ProviderKind(kind)
    except ValueError:
        raise ConnectionRejected(KINDS) from None
    url = base_url.strip().rstrip("/")
    try:
        parts = urlsplit(url)
        host = parts.hostname or ""
        _ = parts.port
    except ValueError:
        raise ConnectionRejected("the base URL is not a valid URL") from None
    if parts.scheme not in ("http", "https") or not host or parts.username or parts.password:
        raise ConnectionRejected("the base URL must be an http(s) URL with a host, without a login")
    local = is_local_host(host)
    if not local and parts.scheme != "https":
        raise ConnectionRejected("a service that is not on this computer must use https")
    return ServiceFields(name=name, kind=chosen_kind.value, base_url=url, host=host, local=local)
