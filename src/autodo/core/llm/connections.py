"""Validating model connections: kinds, classes, hosts and prices (CON-001, design D3).

The host check is on the URL as typed. Names are not resolved, so DNS cannot change the answer
later: a ``local`` model is a loopback or private IP literal, ``localhost`` or a host-gateway name.
"""

from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit

from autodo.core.clients import ALLOWED_NETWORKS
from autodo.core.llm.costs import parse_money
from autodo.ports.llm import ConnectionFields, ModelClass, ProviderKind

HOST_GATEWAY_NAMES = frozenset({"localhost", "host.containers.internal", "host.docker.internal"})
NAME_MAX = 64
CANNOT_EMBED = "this kind of connection cannot be used for searching by meaning"


class ConnectionRejected(Exception):
    """A connection a user may not save. The message is user-facing."""


def is_local_host(host: str) -> bool:
    """Loopback, a WEB-002 private range, ``localhost`` or a host-gateway name."""
    if host.lower() in HOST_GATEWAY_NAMES:
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return any(ip.version == net.version and ip in net for net in ALLOWED_NETWORKS)


def _price(text: str, what: str) -> int | None:
    if not text.strip():
        return None
    try:
        return parse_money(text)
    except ValueError:
        raise ConnectionRejected(f"the {what} price must be a number of 0 or more") from None


def check_connection(
    name: str,
    kind: str,
    base_url: str,
    model: str,
    model_class: str,
    price_in: str,
    price_out: str,
    embedding: bool = False,
) -> ConnectionFields:
    """A user's connection form, validated (CON-001.c, CON-015.b)."""
    name = name.strip()
    if not name or len(name) > NAME_MAX or not name.isprintable():
        raise ConnectionRejected(f"the name must be 1 to {NAME_MAX} printable characters")
    try:
        chosen_kind = ProviderKind(kind)
    except ValueError:
        raise ConnectionRejected("choose openai_compatible or anthropic") from None
    try:
        chosen_class = ModelClass(model_class)
    except ValueError:
        raise ConnectionRejected("choose local, cloud_small or cloud_large") from None
    if embedding and chosen_kind is not ProviderKind.OPENAI_COMPATIBLE:
        raise ConnectionRejected(CANNOT_EMBED)
    model = model.strip()
    if not model:
        raise ConnectionRejected("the model id is required")
    url = base_url.strip().rstrip("/")
    try:
        parts = urlsplit(url)
        host = parts.hostname or ""
        _ = parts.port
    except ValueError:
        raise ConnectionRejected("the base URL is not a valid URL") from None
    if parts.scheme not in ("http", "https") or not host or parts.username or parts.password:
        raise ConnectionRejected("the base URL must be an http(s) URL with a host, without a login")
    if chosen_class is ModelClass.LOCAL:
        if not is_local_host(host):
            raise ConnectionRejected(
                f"a local model must be on this machine or the LAN: {host} is neither a "
                "loopback or private IP address nor a host-gateway name"
            )
    else:
        if parts.scheme != "https":
            raise ConnectionRejected("a cloud model must use https")
        if is_local_host(host):
            raise ConnectionRejected(
                f"{host} is a local or LAN address; use the class local for it"
            )
    return ConnectionFields(
        name=name,
        kind=chosen_kind.value,
        base_url=url,
        host=host,
        model=model,
        model_class=chosen_class,
        price_in_micro=_price(price_in, "input"),
        price_out_micro=_price(price_out, "output"),
        embedding=embedding,
    )
