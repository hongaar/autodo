"""The newest releases from ``https://autodo.now/releases.json`` (spec REL-018, REL-019).

One host, ``autodo.now``, over HTTPS, through :class:`OneHost`, which refuses any other host and
any redirect before a byte is sent (constitution P1). The request is anonymous: no query string,
cookie or credential, and the fixed ``User-Agent: autodo`` without a version (REL-018.a). It gives
up after 10 seconds and reads at most 64 KiB.
"""

from __future__ import annotations

import json
from typing import cast

import httpx2 as httpx

from autodo.adapters.net.onehost import OneHost, Refused
from autodo.ports.releases import FeedFailed, Listed

HOST = "autodo.now"
URL = f"https://{HOST}/releases.json"
TIMEOUT_S = 10.0
MAX_BYTES = 64 * 1024
HEADERS = {"User-Agent": "autodo", "Accept": "application/json"}


def client(inner: httpx.BaseTransport | None = None, timeout_s: float = TIMEOUT_S) -> httpx.Client:
    return httpx.Client(
        transport=OneHost(HOST, inner),
        follow_redirects=False,
        timeout=timeout_s,
        trust_env=False,
        headers=HEADERS,
    )


def parse(body: bytes) -> dict[str, Listed]:
    """The channels in a ``releases.json`` answer; anything else fails the check (REL-019.c)."""
    try:
        data: object = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise FeedFailed("the answer from autodo.now is not valid JSON") from None
    channels = cast("dict[str, object]", data).get("channels") if isinstance(data, dict) else None
    if not isinstance(channels, dict):
        raise FeedFailed("the answer from autodo.now lists no channels")
    found: dict[str, Listed] = {}
    for name, entry in cast("dict[object, object]", channels).items():
        if not isinstance(name, str) or not isinstance(entry, dict):
            continue
        fields = cast("dict[str, object]", entry)
        version, changelog = fields.get("version"), fields.get("changelog")
        if isinstance(version, str) and isinstance(changelog, str):
            found[name] = Listed(version, changelog)
    return found


class AutodoNowFeed:
    """``releases.json`` on autodo.now as a release feed. ``inner`` stands in for the network."""

    host = HOST

    def __init__(self, inner: httpx.BaseTransport | None = None) -> None:
        self.inner = inner

    def latest(self) -> dict[str, Listed]:
        try:
            with client(self.inner) as http, http.stream("GET", URL) as response:
                if response.status_code != 200:
                    raise FeedFailed(f"autodo.now answered with HTTP status {response.status_code}")
                body = b""
                for chunk in response.iter_bytes():
                    body += chunk
                    if len(body) > MAX_BYTES:
                        raise FeedFailed("the answer from autodo.now is larger than 64 KiB")
        except Refused as exc:
            raise FeedFailed(str(exc)) from None
        except httpx.TimeoutException:
            raise FeedFailed("autodo.now did not answer within 10 seconds") from None
        except httpx.HTTPError as exc:
            raise FeedFailed(f"autodo.now could not be reached: {type(exc).__name__}") from None
        return parse(body)
